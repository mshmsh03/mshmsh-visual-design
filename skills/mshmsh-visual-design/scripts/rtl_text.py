#!/usr/bin/env python3
"""rtl_text.py: checks the Kurdish (Sorani) and Arabic text of a piece for the mistakes a keyboard habit makes.

Reads an HTML or SVG file (only its visible text: not tags, attributes, scripts, styles or comments) or a
plain text file, and reports, with the line number and the snippet:

  persian-digits    Persian digits (U+06F0 to U+06F9) in a Kurdish or Arabic piece. Sorani uses the
                    Arabic-Indic digits U+0660 to U+0669 (r12a's Sorani notes say the native digits are "from
                    the range also used for the Arabic language"; CLDR sets ckb numbering to arab).
  mixed-digits      two digit systems in one piece (western digits count only on lines with Arabic script).
  digits-not-chosen digits that are not the system the client chose (--digits).
  ascii-punctuation an ASCII ? , or ; touching an Arabic-script word: use U+061F, U+060C, U+061B (r12a lists
                    the Arabic comma, semicolon and question mark as the Sorani set).
  tatweel           U+0640. Stretching letters is not a way to justify text: the W3C Arabic Layout
                    Requirements say kashida is a typesetting job, at chosen joins, at most one per word.
  arabic-yeh-kaf    (--lang ckb only) Arabic yeh U+064A and Arabic kaf U+0643 in Kurdish words: Sorani uses
                    ی U+06CC and ک U+06A9. r12a's "Confusables & spelling errors" table lists U+064A and U+0643
                    as incorrect.

Sources:
  https://r12a.github.io/scripts/arab/ckb   (Sorani orthography notes, updated 2026-10-04)
  https://www.w3.org/TR/alreq/              (Arabic Layout Requirements 7.2.5, 7.2.6)
  https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/cldr-numbers-full/main/ckb/numbers.json

Usage:
  python rtl_text.py <file> [--lang ckb|ar|fa] [--digits arabic|western|persian] [--json]
Exit 0: nothing found. Exit 1: something found, so it can be a gate. Exit 2: wrong use or a file that can't be read.
Read each finding as a question: the client may have asked for it. Python 3.8, standard library only.
"""
import argparse
import json
import re
import sys
import unicodedata
from html.parser import HTMLParser

AR_DIGITS = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
FA_DIGITS = "\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9"
SYSTEM_NAME = {"arabic": "Arabic-Indic", "persian": "Persian", "western": "western"}
ARABIC_BLOCKS = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))
MARKUP_FILES = (".html", ".htm", ".xhtml", ".svg", ".xml")
SKIP_TAGS = {"script", "style"}


def is_arabic_script(ch):
    o = ord(ch)
    return any(a <= o <= b for a, b in ARABIC_BLOCKS)


def is_arabic_letter(ch):
    return is_arabic_script(ch) and unicodedata.category(ch)[0] == "L" and ch != "\u0640"


class TextLines(HTMLParser):
    """Collects (line number, text) for the visible text of a page, keeping the source line numbers."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.lines = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._skip:
            return
        line = self.getpos()[0]
        for i, part in enumerate(data.split("\n")):
            if part.strip():
                self.lines.append((line + i, part))


def read_lines(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            raw = f.read()
    except (OSError, UnicodeDecodeError) as e:
        sys.stderr.write("I can't read %s (%s). Check the file name, and that it is saved as UTF-8.\n" % (path, e))
        sys.exit(2)
    if path.lower().endswith(MARKUP_FILES):
        parser = TextLines()
        parser.feed(raw)
        parser.close()
        return parser.lines
    return [(i + 1, t) for i, t in enumerate(raw.split("\n")) if t.strip()]


def snippet(text, start, end, pad=14):
    a, b = max(0, start - pad), min(len(text), end + pad)
    return ("..." if a else "") + text[a:b].strip() + ("..." if b < len(text) else "")


def digit_system(ch):
    if ch in AR_DIGITS:
        return "arabic"
    if ch in FA_DIGITS:
        return "persian"
    return "western" if ch in "0123456789" else None


def check(lines, lang, chosen):
    findings = []
    systems = {}
    arabic_letters = 0

    def add(kind, line, snip, message, todo):
        findings.append({"kind": kind, "line": line, "snippet": snip, "message": message, "todo": todo})

    for no, text in lines:
        has_arabic = any(is_arabic_letter(c) for c in text)
        arabic_letters += sum(1 for c in text if is_arabic_letter(c))

        # digits: western ones only count on a line with Arabic script (an "A4" note is not a second system)
        first = {}
        for m in re.finditer(r"[0-9\u0660-\u0669\u06f0-\u06f9]", text):
            s = digit_system(m.group())
            if s == "western" and not has_arabic:
                continue
            systems.setdefault(s, no)
            first.setdefault(s, m)
        want = chosen
        for s, m in first.items():
            sn = snippet(text, m.start(), m.end())
            if want:
                if s != want:
                    add("digits-not-chosen", no, sn,
                        "The client chose %s digits, but this line has %s digits." % (SYSTEM_NAME[want], SYSTEM_NAME[s]),
                        "Change the digits on this line to the %s ones, or ask the client again and write the answer down." % SYSTEM_NAME[want])
            elif s == "persian" and lang in ("ckb", "ar"):
                add("persian-digits", no, sn,
                    "Persian digits (U+06F0 to U+06F9) in a %s piece. They look almost the same as the right ones, "
                    "but a native reader sees that 4, 5 and 6 are wrong." % ("Kurdish" if lang == "ckb" else "Arabic"),
                    "Use the Arabic-Indic digits U+0660 to U+0669 (\u0660 to \u0669), or western 0 to 9 if the client prefers.")
            elif s == "arabic" and lang == "fa":
                add("arabic-indic-digits", no, sn,
                    "Arabic-Indic digits (U+0660 to U+0669) in a Persian piece. Persian has its own digits.",
                    "Use the Persian digits U+06F0 to U+06F9, or western 0 to 9 if the client prefers.")

        # punctuation: an ASCII mark with an Arabic-script letter right beside it
        for m in re.finditer(r"[?,;]", text):
            i = m.start()
            j = i - 1
            while j >= 0 and unicodedata.category(text[j]).startswith("M"):
                j -= 1
            before = j >= 0 and is_arabic_letter(text[j])
            after = i + 1 < len(text) and is_arabic_letter(text[i + 1])
            if before or after:
                right = {"?": "\u061f (U+061F)", ",": "\u060c (U+060C)", ";": "\u061b (U+061B)"}[m.group()]
                add("ascii-punctuation", no, snippet(text, i, i + 1),
                    "An ASCII \"%s\" touches Arabic-script words. Kurdish and Arabic use their own mark." % m.group(),
                    "Replace it with %s. Keep the client's choice if they asked for the ASCII one, and write it down." % right)

        # tatweel
        n = text.count("\u0640")
        if n:
            i = text.index("\u0640")
            add("tatweel", no, snippet(text, i, i + 1),
                "%d tatweel%s (U+0640) on this line. Stretching letters with tatweel is not a way to justify text; "
                "kashida is a typesetting job, at chosen joins, at most one per word." % (n, "" if n == 1 else "s"),
                "Remove them. Start-align the text, or justify with real kashida in a layout tool and say so in the hand-off.")

        # Arabic yeh and kaf in Kurdish words (Sorani uses ی and ک)
        if lang == "ckb":
            for ch, right, name in (("\u0643", "\u06a9 (U+06A9)", "kaf"), ("\u064a", "\u06cc (U+06CC)", "yeh")):
                i = text.find(ch)
                if i >= 0:
                    add("arabic-yeh-kaf", no, snippet(text, i, i + 1),
                        "Arabic %s (U+%04X) in Kurdish text. Sorani uses %s. The two look alike in many fonts, "
                        "but search and spell-check treat them as different letters." % (name, ord(ch), right),
                        "Change it to %s. If the client typed it this way on purpose, leave it and tell them." % right)

    # mixed digits: one finding for the piece, on the first line of each extra system
    if not chosen and len(systems) > 1:
        names = sorted(systems, key=systems.get)
        add("mixed-digits", min(systems.values()), "",
            "Two digit systems in one piece: %s." % ", ".join("%s (first on line %d)" % (SYSTEM_NAME[s], systems[s]) for s in names),
            "Pick one system for the whole piece (ask the client once) and write it down in DESIGN.md.")
    findings.sort(key=lambda f: (f["line"], f["kind"]))
    return findings, sorted(systems, key=systems.get), arabic_letters


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check Kurdish and Arabic text: digits, punctuation, tatweel, yeh and kaf.")
    ap.add_argument("file", help="an HTML or SVG file, or a plain text file")
    ap.add_argument("--lang", default="ckb", choices=("ckb", "ar", "fa"), help="ckb = Kurdish Sorani (default), ar = Arabic, fa = Persian")
    ap.add_argument("--digits", choices=("arabic", "western", "persian"),
                    help="the digits the client chose: arabic (\u0660-\u0669), western (0-9) or persian (\u06f0-\u06f9)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    lines = read_lines(args.file)
    findings, found, n_arabic = check(lines, args.lang, args.digits)
    if args.json:
        print(json.dumps({"file": args.file, "lang": args.lang, "arabicLetters": n_arabic,
                          "digits": {"chosen": args.digits, "found": found}, "findings": findings}, ensure_ascii=False, indent=2))
        return 1 if findings else 0

    used = ", ".join(SYSTEM_NAME[s] for s in found) if found else "none"
    if not n_arabic:
        print("Checked %s: no Arabic-script text found, so there is nothing to check." % args.file)
        return 0
    if not findings:
        print("Checked %s (%s): nothing found. Digits used: %s." % (args.file, args.lang, used))
        print("(This checks digits, punctuation, tatweel and yeh/kaf only. A native speaker still reads the words.)")
        return 0
    print("Checked %s (%s): %d thing%s to look at. Digits used: %s. Read them as questions, not verdicts.\n"
          % (args.file, args.lang, len(findings), "" if len(findings) == 1 else "s", used))
    for i, f in enumerate(findings, 1):
        print("%d. [%s] line %d%s" % (i, f["kind"], f["line"], (": " + f["snippet"]) if f["snippet"] else ""))
        print("   " + f["message"])
        print("   What to do: " + f["todo"] + "\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())

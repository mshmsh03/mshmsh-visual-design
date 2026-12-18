#!/usr/bin/env python3
"""
recommend.py - choose the option a comparison page recommends, by a fixed rule.

Asked to recommend, a model picks the most familiar option, even when its own card says that look
exists elsewhere: an arch with a rising sun for a bakery called Sunrise, while the idea only that
name could have (the dots of a letter in it as the rays) comes second. This script makes the pick
from what the cards already say, so the recommendation goes to the idea that belongs to the client.

Each option in the page's OPTIONS block (assets/compare.html) answers three things:
    "only":      what in it only this client has, from the inventory ("" for a category idea)
    "looksLike": what it resembles: the category's default, a known mark, a competitor ("" if nothing)
    "fails":     the tests it fails: small sizes, one colour, reversed, the thumbnail, the print size,
                 a meaning that could go wrong (a flag, a party's colours) ([] if none)

The rule, best first; ties keep the page order:
    1. passes its tests, has something only theirs, and looks like nothing found
    2. passes its tests, has something only theirs, but looks like something
    3. passes its tests, a category idea
An option that fails a test is never recommended; if every option fails, nothing is.
The current version (id "0") is there to compare with and is not ranked.

The rule is for the rounds that choose an idea: the direction, and the colours. A round about a
size, a pairing or an arrangement has nothing to rank; its mark is set by hand, from the brief.

Usage:
    python recommend.py .design-options/01-direction/index.html           # check the page's mark
    python recommend.py .design-options/01-direction/index.html --write   # set it

Exit: 0 the page marks the right option (or --write set it); 1 it marks another one, or every option
fails a test; 2 the page can't be read or an option lacks an answer.
"""
import argparse
import json
import re
import sys

START = re.compile(r"\bconst\s+OPTIONS\s*=\s*\[")
WORD = re.compile(r"[A-Za-z_$][\w$]*")
ASK = {"only": 'what in it only this client has, or "" for a category idea',
       "looksLike": 'what it resembles (the category\'s default, a known mark), or "" if nothing',
       "fails": "the tests it fails, or [] if none"}
BY_HAND = ("Nothing to rank: no option says what in it is only theirs or what it looks like. This rule is for "
           "the rounds that choose an idea (the direction, the colours). For a size, a pairing or an arrangement, "
           "set the recommended mark by hand, with the reason from the brief.")


def skip(s, i):
    """Index of the next character that is not white space or a comment."""
    while i < len(s):
        if s[i] in " \t\r\n":
            i += 1
        elif s.startswith("//", i):
            j = s.find("\n", i)
            i = len(s) if j < 0 else j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = len(s) if j < 0 else j + 2
        else:
            break
    return i


def string_end(s, i):
    """Index just past the string literal that starts at s[i]."""
    q, i = s[i], i + 1
    while i < len(s) and s[i] != q:
        i += 2 if s[i] == "\\" else 1
    return i + 1


def options_span(html):
    """Where the OPTIONS array literal starts and ends (brackets included)."""
    m = START.search(html)
    if not m:
        raise ValueError("no `const OPTIONS = [` on the page: start from assets/compare.html")
    start = i = m.end() - 1
    depth = 0
    while i < len(html):
        i = skip(html, i)
        if i >= len(html):
            break
        c = html[i]
        if c in "\"'`":
            i = string_end(html, i)
            continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return start, i + 1
        i += 1
    raise ValueError("the OPTIONS array never closes")


def to_json(s):
    """The array literal as JSON: comments dropped, bare keys quoted, single quotes and trailing commas fixed."""
    out, i = [], 0
    while True:
        i = skip(s, i)
        if i >= len(s):
            return "".join(out)
        c = s[i]
        if c == "`":
            raise ValueError("a `template string` in OPTIONS: use plain quotes")
        if c in "\"'":
            j = string_end(s, i)
            body = re.sub(r"(?<!\\)((?:\\\\)*)\\'", r"\1'", s[i + 1:j - 1])
            if c == "'":
                body = re.sub(r'(?<!\\)((?:\\\\)*)"', r'\1\\"', body)
            out.append('"' + body + '"')
            i = j
            continue
        if c == "," and skip(s, i + 1) < len(s) and s[skip(s, i + 1)] in "]}":
            i += 1
            continue
        w = WORD.match(s, i)
        if w:
            k = skip(s, w.end())
            out.append(f'"{w.group(0)}"' if k < len(s) and s[k] == ":" else w.group(0))
            i = w.end()
            continue
        out.append(c)
        i += 1


def tier(o):
    if o["fails"]:
        return None
    if o["only"].strip():
        return 1 if not o["looksLike"].strip() else 2
    return 3


def why(o):
    if tier(o) is None:
        return "fails " + "; ".join(o["fails"])
    parts = [f"only theirs: {o['only'].strip()}" if o["only"].strip() else "a category idea, nothing only theirs"]
    if o["looksLike"].strip():
        parts.append(f"looks like {o['looksLike'].strip()}")
    return "; ".join(parts + ["passes its tests"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", help="the comparison page (.design-options/<nn-topic>/index.html)")
    ap.add_argument("--write", action="store_true", help="set the recommended mark on the page")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

    try:
        with open(a.page, encoding="utf-8", newline="") as f:
            html = f.read()
        start, end = options_span(html)
        options = json.loads(to_json(html[start:end]))
    except (OSError, ValueError) as e:
        print(f"Can't read the options on {a.page}: {e}", file=sys.stderr)
        return 2

    if not any(k in o for o in options if str(o.get("id")) != "0" for k in ASK):
        print(BY_HAND, file=sys.stderr)
        return 2
    errors, ranked = [], []
    ids = [str(o.get("id", "")) for o in options]
    errors += [f"id {i!r} is used twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for o in options:
        if str(o.get("id")) == "0":
            continue
        label = f'Option {o.get("id", "?")} "{o.get("name", "")}"'
        missing = [k for k in ASK if k not in o]
        errors += [f'{label}: add "{k}": {ASK[k]}' for k in missing]
        if missing:
            continue
        if isinstance(o["fails"], str):
            o["fails"] = [o["fails"]] if o["fails"].strip() else []
        if not (isinstance(o["only"], str) and isinstance(o["looksLike"], str) and isinstance(o["fails"], list)):
            errors.append(f'{label}: "only" and "looksLike" are text, "fails" a list')
            continue
        ranked.append(o)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 2
    if not ranked:
        print("No options to rank (only the current version).", file=sys.stderr)
        return 2
    if not any(o["only"].strip() or o["looksLike"].strip() for o in ranked):
        print(BY_HAND, file=sys.stderr)
        return 2

    passing = [o for o in ranked if tier(o) is not None]
    if not passing:
        print("Every option fails a test: fix them, or deal new ones, before asking.")
        for o in ranked:
            print(f'  {o["id"]} "{o.get("name", "")}": {why(o)}')
        return 1
    best = min(passing, key=lambda o: (tier(o), ranked.index(o)))
    print(f'Recommend {best["id"]} "{best.get("name", "")}": {why(best)}.')
    ties = [o["id"] for o in passing if o is not best and tier(o) == tier(best)]
    if ties:
        print(f"Same rank: {', '.join(ties)}. The first on the page wins; put the one that fits the brief better first.")
    for o in ranked:
        if o is not best:
            print(f'  {o["id"]} "{o.get("name", "")}": {why(o)}.')
    if len(ranked) < 4:
        print(f"{len(ranked)} options. If this is the direction round, it shows 4 or 5 (deal.py deals 5): fewer only when "
              "no more can be built, or when they asked for that number.")
    elif len(ranked) > 5:
        print(f"{len(ranked)} options: keep the 5 most different, or the choice gets harder.")

    marked = [str(o["id"]) for o in options if o.get("recommended")]
    if a.write:
        for o in options:
            o.pop("recommended", None)
        best["recommended"] = True
        text = json.dumps(options, ensure_ascii=False, indent=2)
        if "\r\n" in html:
            text = text.replace("\n", "\r\n")
        with open(a.page, "w", encoding="utf-8", newline="") as f:
            f.write(html[:start] + text + html[end:])
        print(f"Marked {best['id']} Recommended on the page.")
        return 0
    if marked != [str(best["id"])]:
        print(f"The page marks {', '.join(marked) or 'nothing'} Recommended: mark {best['id']}, "
              "or run again with --write.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

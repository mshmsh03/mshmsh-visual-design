"""rtl_text.py: Kurdish and Arabic text checks (digits, punctuation, tatweel, Arabic yeh/kaf in Kurdish),
and the guidance in rtl-kurdish-arabic.md that goes with it."""
import json
import re
import subprocess
import sys

AR = "".join(chr(0x660 + i) for i in range(10))      # Arabic-Indic digits, U+0660 to U+0669
FA = "".join(chr(0x6F0 + i) for i in range(10))      # Persian digits, U+06F0 to U+06F9
QM, COMMA, SEMI, TATWEEL = "\u061f", "\u060c", "\u061b", "\u0640"
ARYEH, ARKAF = "\u064a", "\u0643"                    # Arabic yeh and kaf
KU = "\u0633\u06b5\u0627\u0648 \u062f\u0646\u06cc\u0627"             # a clean Kurdish greeting (ی, not ي)


def page(*paras, lang="ckb"):
    body = "\n".join(f"<p>{p}</p>" for p in paras)
    return (f'<!doctype html>\n<html lang="{lang}" dir="rtl"><head><meta charset="utf-8"><title>t</title>'
            f"<style>p {{ font-family: \"\u0627\u0644\u062e\u0637\", serif; margin: 1,2; }}</style></head>\n"
            f"<body>\n{body}\n</body></html>\n")


def run(ctx):
    script = ctx.sd / "scripts" / "rtl_text.py"
    ctx.step("scripts/rtl_text.py exists", script.exists())
    guidance(ctx)
    if not script.exists():
        return
    d = ctx.out / "rtl_text"
    d.mkdir(exist_ok=True)

    def make(name, text):
        p = d / name
        p.write_text(text, encoding="utf-8", newline="\n")
        return p

    def rt(*args):
        return subprocess.run([sys.executable, "-X", "utf8", str(script), *map(str, args)], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=60)

    def found(p, *args):
        r = rt(p, "--json", *args)
        try:
            data = json.loads(r.stdout)
        except ValueError:
            return r, None, []
        return r, data, sorted({f["kind"] for f in data["findings"]})

    # --- a clean piece, and what it says about its digits
    clean = make("clean.html", page(f"{KU}{COMMA} \u0646\u0631\u062e: {AR[3]}{chr(0x66c)}{AR[5]}{AR[0]}{AR[0]} IQD{QM}"))
    r, data, kinds = found(clean)
    ctx.step("a Kurdish page with Arabic-Indic digits and Arabic punctuation is clean (exit 0), and says which digits it uses",
             r.returncode == 0 and kinds == [] and data["digits"]["found"] == ["arabic"], r.stdout + r.stderr)
    r = rt(clean)
    ctx.step("plain output for a clean piece says so and names the digit system, with exit 0",
             r.returncode == 0 and "nothing" in r.stdout.lower() and "Arabic-Indic" in r.stdout, r.stdout + r.stderr)

    # --- digits
    p = make("persian.html", page(KU, f"\u0646\u0631\u062e: {FA[3]}{FA[5]}{FA[0]}{FA[0]} IQD"))
    r, data, kinds = found(p)
    f = [x for x in (data or {"findings": []})["findings"] if x["kind"] == "persian-digits"]
    ctx.step("Persian digits (U+06F0 to U+06F9) in a Kurdish page are flagged, with the line and the fix",
             r.returncode == 1 and kinds == ["persian-digits"] and f and f[0]["line"] == 5
             and "U+0660" in f[0]["todo"] and FA[3] in f[0]["snippet"], r.stdout + r.stderr)
    r2, _, kinds2 = found(p, "--lang", "ar")
    ctx.step("the same Persian digits are flagged in an Arabic piece too", r2.returncode == 1 and kinds2 == ["persian-digits"],
             r2.stdout + r2.stderr)
    r3, _, kinds3 = found(p, "--lang", "fa")
    ctx.step("and are right in a Persian piece (--lang fa)", r3.returncode == 0 and kinds3 == [], r3.stdout + r3.stderr)
    r4, _, kinds4 = found(make("fa-arabic.html", page(KU, f"{AR[3]}{AR[5]}", lang="fa")), "--lang", "fa")
    ctx.step("Arabic-Indic digits in a Persian piece are flagged", r4.returncode == 1 and bool(kinds4), r4.stdout + r4.stderr)

    p = make("mixed.html", page(f"{KU} {AR[1]}{AR[2]}", f"{KU} 12"))
    r, data, kinds = found(p)
    ctx.step("two digit systems in one piece (Arabic-Indic and western) are flagged as mixed, and both are named",
             r.returncode == 1 and kinds == ["mixed-digits"] and set(data["digits"]["found"]) == {"arabic", "western"}
             and "western" in r.stdout and "Arabic-Indic" in r.stdout, r.stdout + r.stderr)
    p = make("mixed2.html", page(f"{KU} {AR[1]}", f"{KU} {FA[2]}"))
    r, data, kinds = found(p)
    ctx.step("Arabic-Indic mixed with Persian digits is flagged as mixed", "mixed-digits" in kinds, r.stdout + r.stderr)

    p = make("western.html", page(f"{KU}{COMMA} 3,500 IQD 0750 123 4567"))
    r, data, kinds = found(p)
    ctx.step("western digits alone are fine when the client chose them: clean, and the report says 'western'",
             r.returncode == 0 and kinds == [] and data["digits"]["found"] == ["western"], r.stdout + r.stderr)
    r = rt(p)
    ctx.step("plain output names the western digits too", "western" in r.stdout.lower(), r.stdout)
    latin = make("latin-numbers.html", page(f"{KU}", "Salim Street 2026, A4"))
    r, data, kinds = found(latin)
    ctx.step("western digits inside Latin-only lines are not counted as a second system (a Kurdish page with an A4 note)",
             r.returncode == 0 and kinds == [] and data["digits"]["found"] == [], r.stdout + r.stderr)

    p = make("chosen.html", page(f"{KU} {AR[1]}{AR[2]}"))
    r, data, kinds = found(p, "--digits", "western")
    ctx.step("--digits western with Arabic-Indic digits on the piece: flagged against the client's choice",
             r.returncode == 1 and kinds == ["digits-not-chosen"] and data["digits"]["chosen"] == "western"
             and "western" in data["findings"][0]["message"], r.stdout + r.stderr)
    r, _, kinds = found(p, "--digits", "arabic")
    ctx.step("--digits arabic with Arabic-Indic digits: clean", r.returncode == 0 and kinds == [], r.stdout + r.stderr)
    r, _, kinds = found(make("chosen2.html", page(f"{KU} {FA[1]}{FA[2]}")), "--digits", "arabic")
    ctx.step("--digits arabic with Persian digits: flagged", r.returncode == 1 and bool(kinds), r.stdout + r.stderr)
    r, _, kinds = found(make("chosen3.html", page(f"{KU} {FA[1]}{FA[2]}")), "--digits", "persian")
    ctx.step("--digits persian is the client's word: Persian digits are then left alone", r.returncode == 0 and kinds == [],
             r.stdout + r.stderr)
    r, _, kinds = found(make("chosen4.html", page(f"{KU} 12")), "--digits", "arabic")
    ctx.step("--digits arabic with western digits on the piece: flagged", r.returncode == 1 and kinds == ["digits-not-chosen"],
             r.stdout + r.stderr)

    # --- punctuation
    for mark, name in (("?", "question mark"), (",", "comma"), (";", "semicolon")):
        p = make(f"ascii-{name.split()[0]}.html", page(f"{KU}{mark} {KU}"))
        r, data, kinds = found(p)
        ctx.step(f"an ASCII {name} touching Kurdish words is flagged", r.returncode == 1 and kinds == ["ascii-punctuation"],
                 r.stdout + r.stderr)
    p = make("ascii-lead.html", page(f"{KU} ?{KU[:3]}"))
    r, data, kinds = found(p)
    ctx.step("an ASCII mark touching the NEXT Arabic-script word (no space after it) is flagged too",
             kinds == ["ascii-punctuation"], r.stdout + r.stderr)
    p = make("ascii-msg.html", page(KU, f"{KU}? {KU}"))
    r, data, kinds = found(p)
    f = data["findings"][0] if data and data["findings"] else {}
    ctx.step("the punctuation finding names the line, shows the snippet and gives the Arabic mark (U+061F)",
             f.get("line") == 5 and "?" in f.get("snippet", "") and "U+061F" in f.get("todo", ""), r.stdout)
    p = make("latin-punct.html", page(f"{KU}{COMMA} {KU}{QM}", "Hello, world? Yes; no.", f"Cafe, {KU}", "1,2"))
    r, data, kinds = found(p)
    ctx.step("ASCII punctuation in Latin text, or after a space beside Latin words, is left alone",
             r.returncode == 0 and "ascii-punctuation" not in kinds, r.stdout + r.stderr)

    # --- tatweel
    p = make("tatweel.html", page(f"\u0633{TATWEEL}{TATWEEL}\u0644\u0627\u0648 {KU}"))
    r, data, kinds = found(p)
    f = data["findings"][0] if data and data["findings"] else {}
    ctx.step("a tatweel (U+0640) is flagged, with the line and a plain reason",
             r.returncode == 1 and kinds == ["tatweel"] and f.get("line") == 4 and "kashida" in f.get("message", "").lower(),
             r.stdout + r.stderr)
    p = make("tatweel-entity.html", page(f"\u0633&#x640;\u0644\u0627\u0648", f"\u0633&#1600;\u0644\u0627\u0648"))
    r, data, kinds = found(p)
    ctx.step("a tatweel written as an HTML character reference (&#x640; or &#1600;) is found on both lines",
             kinds == ["tatweel"] and {x["line"] for x in data["findings"]} == {4, 5}, r.stdout + r.stderr)
    r, _, kinds = found(p, "--lang", "ar")
    ctx.step("tatweel is flagged for Arabic too", kinds == ["tatweel"], r.stdout + r.stderr)

    # --- Kurdish letters (r12a: Arabic yeh and kaf are listed as incorrect in Sorani)
    p = make("yeh-kaf.html", page(f"\u0643\u062a\u06ce\u0628", f"{ARYEH}\u0627\u0631", KU))
    r, data, kinds = found(p)
    got = {x["line"]: x for x in data["findings"]} if data else {}
    ctx.step("Arabic kaf and yeh in Kurdish words are flagged, line by line, naming ک U+06A9 and ی U+06CC",
             r.returncode == 1 and kinds == ["arabic-yeh-kaf"] and set(got) == {4, 5}
             and "U+06A9" in got[4]["todo"] and "U+06CC" in got[5]["todo"], r.stdout + r.stderr)
    r, _, kinds = found(p, "--lang", "ar")
    ctx.step("the same letters are right in Arabic (--lang ar): clean", r.returncode == 0 and kinds == [], r.stdout + r.stderr)
    r, _, kinds = found(p, "--lang", "fa")
    ctx.step("the rule is for Kurdish only: --lang fa leaves yeh and kaf alone (no source was checked for Persian)",
             r.returncode == 0 and kinds == [], r.stdout + r.stderr)

    # --- what is read: text only, any file type
    p = make("svg.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">\n<text x="1" y="5" '
                        f'font-family="a,b">{KU}? {FA[1]}</text>\n</svg>\n')
    r, data, kinds = found(p)
    ctx.step("an SVG's <text> is read, with its line number",
             set(kinds) == {"ascii-punctuation", "persian-digits"} and {x["line"] for x in data["findings"]} == {2},
             r.stdout + r.stderr)
    p = make("note.txt", f"{KU}{COMMA}\n{KU}? {KU}\n")
    r, data, kinds = found(p)
    ctx.step("a plain text file is read line by line", kinds == ["ascii-punctuation"] and data["findings"][0]["line"] == 2,
             r.stdout + r.stderr)
    p = make("tags.html", f'<!doctype html><html lang="ckb"><head><style>p::after{{content:"{KU}?"}}</style>'
                          f'<script>var a="{KU}, {KU}?";</script></head><body><p title="{KU}?" data-x="{KU}?">{KU}</p>'
                          f'<!-- {KU}? --></body></html>')
    r, data, kinds = found(p)
    ctx.step("style, script, comments and attribute values are not text: nothing found",
             r.returncode == 0 and kinds == [], r.stdout + r.stderr)
    p = make("latin.html", "<!doctype html><html><body><p>Hello, world? 2026</p></body></html>")
    r, data, kinds = found(p)
    ctx.step("a page with no Arabic-script text is clean and says there was none",
             r.returncode == 0 and data["arabicLetters"] == 0 and "no arabic-script text" in rt(p).stdout.lower(),
             r.stdout + r.stderr)

    # --- the interface
    r = rt(d / "no-such-file.html")
    ctx.step("a file that is not there gives exit 2 and a plain message", r.returncode == 2 and r.stderr.strip() != "",
             r.stdout + r.stderr)
    ctx.step("a language that is not ckb, ar or fa gives exit 2", rt(clean, "--lang", "en").returncode == 2)
    ctx.step("a digit system that is not arabic, western or persian gives exit 2", rt(clean, "--digits", "roman").returncode == 2)
    ctx.step("no file at all gives exit 2", rt().returncode == 2)
    r = rt(make("two.html", page(f"{KU}? {AR[1]} 1")))
    ctx.step("plain output lists each finding with where, what is wrong and what to do, with exit 1",
             r.returncode == 1 and "line 4" in r.stdout and "What to do" in r.stdout and "?" in r.stdout, r.stdout + r.stderr)
    src = script.read_text(encoding="utf-8")
    ctx.step("the script uses only the standard library (no pip packages)",
             not re.search(r"^\s*(?:import|from)\s+(?:PIL|zxingcpp|numpy|requests|bs4|lxml|regex)\b", src, re.M))
    ctx.step("the script cites its sources (r12a Sorani notes and the W3C Arabic layout requirements)",
             "r12a.github.io/scripts/arab/ckb" in src and "w3.org/TR/alreq" in src)


def section(text, number):
    m = re.search(r"^## %d\. [^\n]*\n(.*?)(?=^## |\Z)" % number, text, re.S | re.M)
    return m.group(1) if m else ""


def guidance(ctx):
    rtl = (ctx.sd / "references" / "rtl-kurdish-arabic.md").read_text(encoding="utf-8")
    low = rtl.lower()
    ctx.step("rtl guidance: Sorani digits are U+0660 to U+0669 and not the Persian U+06F0 range, with the r12a and CLDR sources",
             "U+0660" in rtl and "U+06F0" in rtl and "r12a.github.io/scripts/arab/ckb" in rtl and "cldr-json" in rtl)
    ctx.step("rtl guidance: Arabic comma, semicolon and question mark by code point",
             all(c in rtl for c in ("U+060C", "U+061B", "U+061F")))
    ctx.step("rtl guidance: digits and punctuation are asked once per client and written down in DESIGN.md",
             "once" in low and "design.md" in low and "punctuation" in low and "ask" in low)
    sec3 = section(rtl, 3).lower()
    ctx.step("rtl section 3: a justification policy (start-align by default, kashida at chosen joins, never tatweel or wide gaps, "
             "said in the hand-off), with the W3C source",
             "start-align by default" in sec3 and "at most one kashida" in sec3 and "never tatweel" in sec3
             and "wide word gaps" in sec3 and "hand-off" in sec3 and "w3.org/tr/alreq" in sec3 and "nemeth" in sec3)
    sec8 = section(rtl, 8)
    ctx.step("rtl section 8: says to run rtl_text.py on every piece with Kurdish or Arabic text, before showing it, with the client's --digits",
             "rtl_text.py" in sec8 and "before showing" in sec8 and "--digits" in sec8 and "every piece" in sec8)
    sec5 = section(rtl, 5)
    ctx.step("rtl section 5: the digit, punctuation and letter rules are in the numbers section",
             all(x in sec5 for x in ("U+0660", "U+06F0", "U+061F", "U+06CC")) and "once" in sec5.lower())
    ctx.step("rtl guidance: the Arabic yeh and kaf rule has its source (r12a, confusables)", "confusable" in low)

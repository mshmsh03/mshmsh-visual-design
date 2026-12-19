"""tells.mjs --brief: text on the piece that the client never wrote. Plus the rule in review.md."""
import json
import subprocess

KU_BRIEF = "\u06a9\u0627\u0641\u06ce \u0647\u0647\u0648\u0631\u0627\u0645\u0627\u0646 \u0698\u0645\u0627\u0631\u06d5 \u0633\u06d5\u0631\u062f\u0627\u0646\u0645\u0627\u0646 \u0628\u06a9\u06d5"
KU_TAGLINE = "\u0628\u06d5\u0647\u06d5\u0634\u062a\u06cc \u0642\u06d5\u0648\u0627\u0646\u06cc \u0645\u06cc\u0632\u0627\u062c"  # words the client never wrote
AR_BRIEF = "\u0645\u0642\u0647\u0649 \u0627\u0644\u0646\u062c\u0645 \u064a\u0641\u062a\u062d \u0627\u0644\u062c\u0645\u0639\u0629"
AR_TAGLINE = "\u0646\u0643\u0647\u0629 \u0644\u0627 \u062a\u0646\u0633\u0649"

STYLE = ("<style>*{margin:0;padding:0}html,body{width:1080px;height:1350px}body{font:32px Tahoma,Arial,sans-serif}"
         "p,h1,div{margin:12px 40px}</style>")


def html(*parts, lang="en", dir_="ltr"):
    return (f'<!doctype html><html lang="{lang}" dir="{dir_}"><head><meta charset="utf-8"><title>x</title>{STYLE}</head>'
            f"<body>{''.join(parts)}</body></html>")


def run(ctx):
    review = (ctx.sd / "references" / "review.md").read_text(encoding="utf-8")
    low = review.lower()
    ctx.step("review.md: every line of text is in the brief or on a 'Text to check' list the client sees, and tells.mjs --brief is named",
             "every line of text on a piece is either in the brief or on a \"text to check\" list" in low
             and "--brief" in review and "tagline" in low,
             "review.md must state the rule and name the option")
    src = (ctx.sd / "scripts" / "tells.mjs").read_text(encoding="utf-8")
    ctx.step("tells.mjs documents --brief in its header", "--brief" in src.split("import ")[0])
    if not ctx.can_render:
        ctx.skip("tells.mjs --brief on rendered pages", "needs Node 22+ and Chrome or Chromium")
        return
    script = ctx.sd / "scripts" / "tells.mjs"
    d = ctx.out / "brief"
    d.mkdir(exist_ok=True)

    def make(name, text):
        p = d / name
        p.write_text(text, encoding="utf-8", newline="\n")
        return p

    def tells(*args):
        return subprocess.run([ctx.node, str(script), *map(str, args)], capture_output=True, encoding="utf-8",
                              errors="replace", timeout=120)

    def extra(page, brief, *more):
        r = tells(page, "--json", f"--brief={brief}", *more)
        try:
            data = json.loads(r.stdout)
        except ValueError:
            return r, None
        return r, [f for f in data["findings"] if f["kind"] == "text-not-in-brief"]

    en_brief = make("brief-en.txt", "Cafe Hawraman\nGrand opening 12 March 2027, 5 pm\nSalim Street, Slemani\n")
    poster = make("poster.html", html(
        "<h1>Café Hawraman</h1>", "<p>Opening &mdash; 12 March, 5 pm</p>", "<p>Salim Street, Slemani</p>",
        "<p>A day of music making and family fun</p>", "<p>0750 123 4567</p>"))
    r, found = extra(poster, en_brief)
    ctx.step("an invented tagline is listed, and nothing the brief has is (exit 1)",
             r.returncode == 1 and found is not None and len(found) == 1 and "family fun" in found[0]["text"]
             and "music" in found[0]["words"], r.stdout + r.stderr)
    f = found[0] if found else {}
    ctx.step("the finding says where it is, what is wrong, what to do, and which words are new",
             all(isinstance(f.get(k), str) and f[k] for k in ("kind", "where", "message", "todo")) and isinstance(f.get("words"), list)
             and "client" in f.get("todo", "").lower(), json.dumps(f))
    r = tells(poster, f"--brief={en_brief}")
    ctx.step("plain output has the heading 'Text the brief doesn't have: check each line with the client' and the line",
             "Text the brief doesn't have: check each line with the client" in r.stdout and "A day of music making and family fun" in r.stdout
             and r.returncode == 1, r.stdout + r.stderr)
    ctx.step("plain output does not list the lines that are in the brief",
             "Salim Street, Slemani" not in r.stdout.split("Text the brief doesn't have")[-1], r.stdout)
    r = tells(poster, "--json")
    ctx.step("without --brief nothing about the text is reported (the old behaviour: exit 0 for this page)",
             r.returncode == 0 and "text-not-in-brief" not in r.stdout, r.stdout + r.stderr)

    ok = make("ok.html", html("<h1>CAFE HAWRAMAN!</h1>", "<p>grand opening: 12 march 2027 &middot; 5 PM</p>",
                              "<p>Slemani, Salim street</p>", "<p>3,500 &nbsp; 08:00&ndash;23:00 &#x661;&#x662;</p>"))
    r, found = extra(ok, en_brief)
    ctx.step("case, punctuation, accents, word order and numbers do not count: a page made only of brief words is clean (exit 0)",
             r.returncode == 0 and found == [], r.stdout + r.stderr)

    glued = make("glued.html", html("<p>Opening 12th March, 5 pm</p>", "<p>Salim Street</p>"))
    r, found = extra(glued, make("brief-glued.txt", "Opening 12th March 5pm\nSalim Street\n"))
    ctx.step("'5pm' in the brief and '5 pm' on the piece are the same words (digits and letters are split apart)",
             r.returncode == 0 and found == [], r.stdout + r.stderr)

    accents = make("accents.html", html("<p>Crème brûlée menu</p>", "<p>Salim Street</p>"))
    r, found = extra(accents, make("brief-accents.txt", "Creme brulee menu\nSalim Street\n"))
    ctx.step("accents in the middle of a word do not make it new (Crème brûlée is Creme brulee)",
             r.returncode == 0 and found == [], r.stdout + r.stderr)

    br = make("br.html", html("<h1>Café Hawraman<br>Best coffee in town<br>Slemani</h1>"))
    r, found = extra(br, en_brief)
    ctx.step("lines split by <br> are checked one by one: only the invented line is listed",
             found is not None and [x["text"] for x in found] == ["Best coffee in town"], r.stdout + r.stderr)
    hidden = make("hidden.html", html("<p>Salim Street</p>", '<p style="display:none">Secret tagline here</p>',
                                      '<div style="visibility:hidden">Also hidden</div>', '<span hidden>Not shown</span>'))
    r, found = extra(hidden, en_brief)
    ctx.step("text the viewer cannot see (display none, hidden) is not listed", r.returncode == 0 and found == [], r.stdout + r.stderr)
    svg = make("svg.html", html("<p>Salim Street</p>", '<svg width="600" height="100"><text x="10" y="50" font-size="32">Taste the magic</text>'
                                '<text x="10" y="90" font-size="32">Cafe Hawraman</text></svg>'))
    r, found = extra(svg, en_brief)
    ctx.step("text inside an SVG is checked too, one line per <text>",
             found is not None and [x["text"] for x in found] == ["Taste the magic"], r.stdout + r.stderr)
    twice = make("twice.html", html("<p>Fresh every day</p>", "<p>Fresh every day</p>", "<p>Salim Street</p>"))
    r, found = extra(twice, en_brief)
    ctx.step("the same invented line twice is listed once, with its count",
             found is not None and len(found) == 1 and found[0].get("count") == 2, r.stdout + r.stderr)

    # Kurdish and Arabic
    ku_brief = make("brief-ku.txt", KU_BRIEF + "\n")
    ku_ok = make("ku-ok.html", html(f"<p>{KU_BRIEF.split()[0]} {KU_BRIEF.split()[1]}</p>",
                                    f"<p>{KU_BRIEF.split()[3]}\u060c {KU_BRIEF.split()[4]}\u061f \u0663\u066c\u0665\u0660\u0660</p>",
                                    f"<p>{KU_BRIEF.split()[2]}</p>", lang="ckb", dir_="rtl"))
    r, found = extra(ku_ok, ku_brief)
    ctx.step("Kurdish: brief words in another order, with Arabic punctuation and Arabic-Indic digits, are clean",
             r.returncode == 0 and found == [], r.stdout + r.stderr)
    ku_bad = make("ku-bad.html", html(f"<p>{KU_BRIEF.split()[0]} {KU_BRIEF.split()[1]}</p>", f"<p>{KU_TAGLINE}</p>", lang="ckb", dir_="rtl"))
    r, found = extra(ku_bad, ku_brief)
    ctx.step("Kurdish: a line of words the client never wrote is listed, and the report shows the Kurdish text",
             r.returncode == 1 and found is not None and len(found) == 1 and found[0]["text"] == KU_TAGLINE, r.stdout + r.stderr)
    r = tells(ku_bad, f"--brief={ku_brief}")
    ctx.step("Kurdish: plain output prints the line itself", KU_TAGLINE in r.stdout, r.stdout[-400:] + r.stderr)
    ku_mark = make("ku-mark.html", html(f"<p>\u06a9\u0627\u0641\u06cc\u200c \u0647\u0647\u0648\u0631\u0627\u0645\u0627\u0646</p>", lang="ckb", dir_="rtl"))
    r, found = extra(ku_mark, make("b-ku2.txt", "\u06a9\u0627\u0641\u06cc \u0647\u0647\u0648\u0631\u0627\u0645\u0627\u0646\n"))
    ctx.step("Kurdish: a joiner (ZWNJ U+200C) in the piece does not make a word new", r.returncode == 0 and found == [], r.stdout + r.stderr)
    ar_brief = make("brief-ar.txt", AR_BRIEF + "\n")
    ar_page = make("ar.html", html(f"<p>{AR_BRIEF}</p>", f"<p>{AR_TAGLINE}</p>", lang="ar", dir_="rtl"))
    r, found = extra(ar_page, ar_brief)
    ctx.step("Arabic: only the line the brief does not have is listed",
             found is not None and len(found) == 1 and found[0]["text"] == AR_TAGLINE, r.stdout + r.stderr)
    tat = make("ar-tat.html", html("<p>\u0645\u0642\u0647\u0640\u0640\u0649 \u0627\u0644\u0646\u062c\u0645 \u064a\u0641\u062a\u062d \u0627\u0644\u062c\u0645\u0639\u0629</p>",
                                   lang="ar", dir_="rtl"))
    r, found = extra(tat, ar_brief)
    ctx.step("Arabic: a tatweel or a vowel mark does not make a word new", r.returncode == 0 and found == [], r.stdout + r.stderr)

    arabic_forms = make("ku-arabic-forms.html", html("<p>\u06a9\u0627\u0641\u06cc \u0646\u0627\u0648\u06cc \u06a9\u0648\u06cc\u0631\u0627</p>", lang="ckb", dir_="rtl"))
    r, found = extra(arabic_forms, make("brief-arabic-forms.txt", "\u0643\u0627\u0641\u064a \u0646\u0627\u0648\u064a \u0643\u0648\u064a\u0631\u0627\n"))
    ctx.step("a brief typed with Arabic kaf and yeh matches the piece's Kurdish ک and ی (spelling is rtl_text.py's job, not a new word)",
             r.returncode == 0 and found == [], r.stdout + r.stderr)

    # the interface
    r = tells(poster, f"--brief={d / 'nope.txt'}")
    ctx.step("a brief file that is not there gives exit 2 and a plain message", r.returncode == 2 and r.stderr.strip() != "", r.stdout + r.stderr)
    r = tells(poster, "--brief")
    ctx.step("--brief with no file name gives exit 2 and says what to give", r.returncode == 2 and "--brief" in r.stderr, r.stdout + r.stderr)
    r = tells(make("three.html", html(*[f"<div style='width:300px;height:300px;background:#123;color:#fff'>Salim</div>"] * 3)),
              f"--brief={en_brief}", "--json")
    kinds = sorted({f["kind"] for f in json.loads(r.stdout)["findings"]}) if r.stdout.strip().startswith("{") else None
    ctx.step("--brief still reports the other tells (three identical boxes) next to the text list", kinds == ["repeat"], r.stdout + r.stderr)

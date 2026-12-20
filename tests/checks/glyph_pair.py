"""glyph_check.py --pair: the size to set Kurdish at next to a Latin face, measured from the two fonts.
Two tiny fonts are built here with known heights (per 1000 units): the Latin x-height 500 and
capitals 700; the Kurdish letter bodies (و ه م ص) 400 in the middle and tall letters (ا ل ک) 700 in
the middle, each letter a little different, so the middle value has to be used. The bodies
match the x-height at 1.25x the Latin size, the tall letters match the capitals at 1.00x, and the
starting point between them (their geometric mean) is 1.12x."""
import json


def build(path, heights, x_height=0, cap_height=0):
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    names = [".notdef"] + ["g%d" % i for i in range(len(heights))]

    def box(h):
        pen = TTGlyphPen(None)
        pen.moveTo((50, 0))
        pen.lineTo((50, h))
        pen.lineTo((450, h))
        pen.lineTo((450, 0))
        pen.closePath()
        return pen.glyph()

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({ord(ch): "g%d" % i for i, ch in enumerate(heights)})
    glyphs = {".notdef": box(600)}
    for i, ch in enumerate(heights):
        glyphs["g%d" % i] = box(heights[ch])
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (500, 50) for n in names})
    fb.setupHorizontalHeader(ascent=900, descent=-300)
    fb.setupNameTable({"familyName": path.stem, "styleName": "Regular"})
    fb.setupOS2(sxHeight=x_height, sCapHeight=cap_height, version=4)
    fb.setupPost()
    fb.save(str(path))


def run(ctx):
    try:
        import fontTools  # noqa: F401
    except ImportError:
        ctx.skip("glyph_check.py --pair", "fontTools is not installed (python -m pip install fonttools)")
        return
    gc = ctx.sd / "scripts" / "glyph_check.py"
    latin = ctx.out / "pair-latin.ttf"
    kurdish = ctx.out / "pair-kurdish.ttf"
    kufi = ctx.out / "pair-kufi.ttf"
    build(latin, {"x": 500, "H": 700, "o": 510}, x_height=500, cap_height=700)
    # Heights differ letter by letter (ه is taller, as in real faces); the middle value is what counts.
    # Middle body 400 (average 435), middle tall letter 700 (average 717): neither the average,
    # the tallest letter nor one more letter in the group gives the same answer.
    build(kurdish, {"و": 380, "ه": 560, "م": 390, "ص": 410, "ا": 700, "ل": 760, "ک": 690})
    build(kufi, {"و": 480, "ه": 640, "م": 490, "ص": 510, "ا": 700, "ل": 760, "ک": 690})

    r = ctx.py(gc, "--pair", latin, kurdish)
    o = r.stdout + r.stderr
    ctx.step("--pair says the Kurdish bodies match the Latin x-height at 1.25x", r.returncode == 0 and "1.25" in o, o)
    ctx.step("... that its tall letters match the Latin capitals at 1.00x", "1.00" in o, o)
    ctx.step("... and gives 1.12x as the place to start, to be decided by eye from renders",
             "1.12" in o and "eye" in o.lower(), o)
    ctx.step("... with three sizes to render side by side around it (1.08x, 1.12x and 1.16x)",
             "1.08x" in o and "1.16x" in o and "side by side" in o, o)

    r = ctx.py(gc, "--pair", latin, kurdish, "--json")
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = {}
    ctx.step("--pair --json gives body_match, tall_match and start",
             r.returncode == 0 and abs(d.get("body_match", 0) - 1.25) < 0.005 and abs(d.get("tall_match", 0) - 1.0) < 0.005
             and abs(d.get("start", 0) - 1.12) < 0.005, r.stdout + r.stderr)

    r = ctx.py(gc, "--pair", latin, kufi, "--json")
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = {}
    ctx.step("a Kurdish face with bodies as tall as the x-height needs no enlarging (start 1.00x)",
             r.returncode == 0 and abs(d.get("body_match", 0) - 1.0) < 0.005 and abs(d.get("start", 0) - 1.0) < 0.005, r.stdout + r.stderr)

    r = ctx.py(gc, "--pair", kurdish, latin)
    o = r.stdout + r.stderr
    ctx.step("the fonts given the wrong way round: exit 2, and it says the second font has no Kurdish letters",
             r.returncode == 2 and "second" in o and "Kurdish" in o, o)

    for name in ("craft.md", "identity.md", "graphic.md"):
        text = (ctx.sd / "references" / name).read_text(encoding="utf-8")
        ctx.step(f"{name} sends the Kurdish size to glyph_check.py --pair, not one range for every face",
                 "glyph_check.py --pair" in text and "1.09 to 1.15x" not in text)
    skill = (ctx.sd / "SKILL.md").read_text(encoding="utf-8")
    line = next((l for l in skill.splitlines() if "`scripts/glyph_check.py" in l), "")
    ctx.step("SKILL.md's glyph_check.py line names --pair", "--pair" in line, line)
    newest = next(e for e in (ctx.root / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ") if e.startswith("3.4.0 "))
    ctx.step("the newest changelog entry tells about --pair and the measured spread", "--pair" in newest and "Naskh" in newest)
    guide = (ctx.sd / "references" / "rtl-kurdish-arabic.md").read_text(encoding="utf-8")
    ctx.step("rtl-kurdish-arabic.md points to --pair and gives the measured spread by face (Kufi about 1.05, Naskh about 1.5 to match the bodies)",
             "--pair" in guide and "1.05" in guide and "Naskh" in guide and "2026-12-19" in guide, "")

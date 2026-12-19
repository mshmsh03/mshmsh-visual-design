"""glyph_joins.py: glyph_check.py --joins finds Arabic-script letters that a font has but does not join.

Tiny fonts are built here (fontTools FontBuilder + feaLib), so no real font is needed:
- one that maps beh, lam-with-small-v (ڵ) and reh-with-stroke (ڕ) but only gives beh its joined forms;
- one where every letter has what it needs, ڕ (right-joining) with a last form only and ڵ with no middle form;
- one with no ڵ at all.
"""
import os
import subprocess
import sys

BEH, LLAM, RREH = 0x0628, 0x06B5, 0x0695


def build(path, forms):
    """forms: {codepoint: set of 'init' 'medi' 'fina'} for every letter the font maps."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

    names = {cp: f"uni{cp:04X}" for cp in forms}
    order = [".notdef"]
    for cp in forms:
        order.append(names[cp])
        order += [f"{names[cp]}.{f}" for f in ("init", "medi", "fina") if f in forms[cp]]
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({cp: names[cp] for cp in forms})
    glyphs, metrics = {}, {}
    for i, g in enumerate(order):
        pen = TTGlyphPen(None)
        w = 100 + 40 * i  # a different outline for every glyph, so the glyphs really differ
        pen.moveTo((50, 0)); pen.lineTo((50, 400)); pen.lineTo((50 + w, 400)); pen.lineTo((50 + w, 0)); pen.closePath()
        glyphs[g] = pen.glyph()
        metrics[g] = (w + 100, 50)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({"familyName": "Tiny Joins", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    fb.setupPost()
    fea = ""
    for feat in ("init", "medi", "fina"):
        subs = [f"    sub {names[cp]} by {names[cp]}.{feat};" for cp in forms if feat in forms[cp]]
        if subs:
            fea += f"feature {feat} {{\n" + "\n".join(subs) + f"\n}} {feat};\n"
    addOpenTypeFeaturesFromString(fb.font, fea)
    fb.save(path)


def run(ctx):
    try:
        import fontTools  # noqa: F401
        import uharfbuzz  # noqa: F401
    except ImportError as e:
        ctx.skip("glyph_check.py --joins", f"needs fonttools and uharfbuzz ({e.name} is missing)")
        return
    script = ctx.sd / "scripts" / "glyph_check.py"
    d = ctx.out / "joins"
    d.mkdir(exist_ok=True)
    allf = {"init", "medi", "fina"}
    build(d / "broken.ttf", {BEH: allf, LLAM: set(), RREH: set()})
    build(d / "good.ttf", {BEH: allf, LLAM: {"init", "fina"}, RREH: {"fina"}, 0x0621: set()})
    build(d / "noinit.ttf", {BEH: allf, LLAM: {"medi", "fina"}})
    build(d / "nofina.ttf", {BEH: allf, LLAM: {"init", "medi"}, RREH: set()})
    build(d / "nolam.ttf", {BEH: allf, RREH: {"fina"}})

    r = ctx.py(script, d / "broken.ttf", "--joins", "--text", "بڵڕ")
    out = r.stdout
    step = ctx.step
    step("--joins on a font that maps ڵ and ڕ but gives them no joined forms: names both, exit 1",
         r.returncode == 1 and "ڵ (U+06B5) doesn't join" in out and "ڕ (U+0695) doesn't join" in out, out + r.stderr)
    step("--joins does not blame ب, which has all its forms", "ب (U+0628)" not in out, out)
    step("a finding says what the reader sees: the standalone shape inside words and what it is cut off from",
         "standalone shape" in out and "cut off" in out, out)
    r = ctx.py(script, d / "good.ttf", "--joins", "--text", "بڵڕ")
    step("--joins on a font where every letter has its forms (ڕ right-joining with a last form only, ڵ with no middle"
         " form): nothing reported, exit 0",
         r.returncode == 0 and "doesn't join" not in r.stdout and "OK joins" in r.stdout, r.stdout + r.stderr)
    r = ctx.py(script, d / "noinit.ttf", "--joins", "--text", "بڵ")
    step("a dual-joining letter with no first form is named, with what the reader sees at the start of a word",
         r.returncode == 1 and "ڵ (U+06B5) doesn't join" in r.stdout and "start of a word" in r.stdout
         and "ب (U+0628)" not in r.stdout, r.stdout + r.stderr)
    r = ctx.py(script, d / "nofina.ttf", "--joins", "--text", "بڵڕ")
    step("a dual-joining letter with no last form, and a right-joining one with no last form, are both named",
         r.returncode == 1 and "ڵ (U+06B5) doesn't join" in r.stdout and "ڕ (U+0695) doesn't join" in r.stdout
         and "after another letter" in r.stdout and "ب (U+0628)" not in r.stdout, r.stdout + r.stderr)
    r = ctx.py(script, d / "nolam.ttf", "--joins", "--text", "بڵ")
    step("a letter the font lacks is left to the character-map check: not called joining, not called broken",
         r.returncode == 1 and "doesn't join" not in r.stdout and "OK joins: 1/1" in r.stdout
         and "not checked" in r.stdout and "ڵ" in r.stdout.split("not checked")[1], r.stdout + r.stderr)
    r = ctx.py(script, d / "good.ttf", "--joins", "--text", "ء")
    step("a letter that does not join (hamza ء) is skipped, with no finding and exit 0",
         r.returncode == 0 and "doesn't join" not in r.stdout, r.stdout + r.stderr)
    r = ctx.py(script, d / "good.ttf", "--text", "بڵڕ")
    step("without --joins the join check does not run", "joins" not in r.stdout, r.stdout + r.stderr)
    # No uharfbuzz: a stand-in module that fails to import, found first on the path.
    stub = ctx.out / "joins_stub"
    stub.mkdir(exist_ok=True)
    (stub / "uharfbuzz.py").write_text("raise ImportError('stub')\n", encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(stub))
    r = subprocess.run([sys.executable, str(script), str(d / "good.ttf"), "--joins", "--text", "ب"],
                       capture_output=True, text=True, env=env)
    step("without uharfbuzz --joins says how to get it and exits 2",
         r.returncode == 2 and "pip install uharfbuzz" in r.stderr, r.stdout + r.stderr)

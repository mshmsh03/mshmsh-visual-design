"""SKILL.md, README.md, the newest changelog entry and catalogs.md tell about what the 2026-12-19
builds added: the joining check, logo_gaps.py and the sticker cut, the local-source cards and the
guide gaps. Kept apart from the feature files, so a feature that skips (no Pillow, no uharfbuzz)
never skips these."""
import re


def line(text, needle):
    return next((l for l in text.splitlines() if needle in l), "")


def run(ctx):
    skill = (ctx.sd / "SKILL.md").read_text(encoding="utf-8")
    readme = (ctx.root / "README.md").read_text(encoding="utf-8")
    newest = (ctx.root / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ")[1]
    cat = (ctx.sd / "references" / "catalogs.md").read_text(encoding="utf-8")

    gl = line(skill, "`scripts/glyph_check.py")
    ctx.step("SKILL.md: the glyph_check.py line names --joins and uharfbuzz", "--joins" in gl and "uharfbuzz" in gl, gl)
    ctx.step("SKILL.md: looking before asking runs glyph_check.py <font> --joins --sets kurdish on a font for a Kurdish piece",
             re.search(r"glyph_check\.py <font> --joins --sets kurdish", skill) is not None)
    row = line(readme, "| `skills/mshmsh-visual-design/scripts/glyph_check.py`")
    ctx.step("README: the glyph_check.py row says it also finds letters that don't join", "join" in row, row)
    prow = line(cat, "| Parastoo |")
    ctx.step("catalogs.md: the Parastoo row says its ھ (U+06BE) has no end-of-word form, found with --joins",
             "U+06BE" in prow and "--joins" in prow, prow)

    ctx.step("SKILL.md names scripts/logo_gaps.py with --width-mm and the Pillow it needs",
             re.search(r"`scripts/logo_gaps\.py <logo\.png> --width-mm[^\n]*Pillow", skill) is not None)
    ctx.step("README has a row for logo_gaps.py", "| `skills/mshmsh-visual-design/scripts/logo_gaps.py`" in readme)
    dl = line(skill, "`scripts/deal.py")
    ctx.step("SKILL.md: the deal.py line says graphic and print deals keep one card built on a local visual source",
             "local visual source" in dl and "Local source" in dl, dl)

    for word, what in (("--joins", "glyph_check.py --joins"), ("Parastoo", "the font the joining check caught"),
                       ("logo_gaps.py", "logo_gaps.py"), ("Sticker cut", "the sticker cut cell"),
                       ("Local source", "the local-source cards"), ("allergen", "the allergen standard"),
                       ("I like, I wish, what if", "feedback read as a goal")):
        ctx.step(f"the newest changelog entry tells about {what}", word in newest)

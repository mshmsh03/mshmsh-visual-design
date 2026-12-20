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
    newest = next(e for e in (ctx.root / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ") if e.startswith("3.4.0 "))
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

    sl = line(skill, "`scripts/scan_check.py")
    ctx.step("SKILL.md names scripts/scan_check.py with --expect and the zxing-cpp it needs",
             "--expect" in sl and "zxing-cpp" in sl, sl)
    ctx.step("README has a row for scan_check.py", "| `skills/mshmsh-visual-design/scripts/scan_check.py`" in readme)
    refs = ctx.sd / "references"
    for guide, needle in (("graphic.md", "QR codes and links"), ("print.md", "**QR codes:**"), ("packaging.md", "**QR codes:**")):
        gl2 = line((refs / guide).read_text(encoding="utf-8"), needle)
        ctx.step(f"{guide}: the QR line runs scan_check.py on the exported file", "scan_check.py" in gl2, gl2)
    pk = (refs / "packaging.md").read_text(encoding="utf-8")
    ctx.step("packaging.md: barcodes are checked in red light with scan_check.py", "red light" in pk and "scan_check.py" in line(pk, "red light"))

    for word, what in (("scan_check.py", "scan_check.py"), ("--joins", "glyph_check.py --joins"), ("Parastoo", "the font the joining check caught"),
                       ("logo_gaps.py", "logo_gaps.py"), ("Sticker cut", "the sticker cut cell"),
                       ("Local source", "the local-source cards"), ("allergen", "the allergen standard"),
                       ("I like, I wish, what if", "feedback read as a goal")):
        ctx.step(f"the newest changelog entry tells about {what}", word in newest)

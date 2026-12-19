"""The Kurdish font guide says a font must join its letters, how to check it, and where the data comes from."""


def run(ctx):
    text = (ctx.sd / "references" / "rtl-kurdish-arabic.md").read_text(encoding="utf-8")
    sec2 = text.split("## 2. Fonts")[1].split("## 3.")[0]
    ctx.step("rtl-kurdish-arabic.md section 2: run glyph_check.py --joins on any font before a Kurdish piece, with uharfbuzz named",
             "glyph_check.py <font> --joins" in sec2 and "uharfbuzz" in sec2 and "before it goes into a Kurdish piece" in sec2
             and "ArabicShaping.txt" in sec2)
    script = (ctx.sd / "scripts" / "glyph_check.py").read_text(encoding="utf-8")
    ctx.step("glyph_check.py keeps the source of its joining table in a comment", "ArabicShaping.txt" in script.split("def joining_table")[0])

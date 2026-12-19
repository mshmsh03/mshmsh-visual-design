"""Four guide gaps from research_gd.md (sections 8, 10, 7 and 4 part 2): each guide holds the fact and the source
address next to it, in the section where a reader looks."""
import re


def section(text, n):
    m = re.search(r"^## %d\. [^\n]*\n(.*?)(?=^## |\Z)" % n, text, re.S | re.M)
    return m.group(1) if m else ""


def run(ctx):
    ref = ctx.sd / "references"
    ill = (ref / "illustration.md").read_text(encoding="utf-8")
    cho = (ref / "choices.md").read_text(encoding="utf-8")
    gra = (ref / "graphic.md").read_text(encoding="utf-8")
    pac = (ref / "packaging.md").read_text(encoding="utf-8")

    def has(label, sec, *needles, regex=()):
        miss = [n for n in needles if n not in sec] + [r for r in regex if not re.search(r, sec, re.I | re.S)]
        ctx.step(label, not miss, "missing: " + ", ".join(miss))

    # 1. illustration.md section 8: stroke as a share of the icon
    s = section(ill, 8)
    has("illustration.md 8: a scaled icon keeps its stroke as a share (2 px on 24 px is 8.3%, 8 px at 96 px, not 2)",
        s, "8.3%", "96 px", "8 px", regex=(r"share|fraction|proportion",))
    has("illustration.md 8: say the stroke in the hand-off", s, regex=(r"hand-?off",))
    has("illustration.md 8: Lucide's grid as the example, with its page",
        s, "Lucide", "24 x 24", "1 px padding", "2 px", "round", "https://lucide.dev/guide/design/icon-design-guide")
    ctx.step("illustration.md 8 keeps the old line about a 24 px grid and currentColor",
             "24 px grid" in s and "currentColor" in s)

    # 2. choices.md section 7: "I don't like the green"
    s = section(cho, 7)
    has("choices.md 7: 'I don't like the green' is read as a goal the green fails, and the model asks which",
        s, "green", regex=(r"goal", r"stands? out|competitor", r"print", r"read"))
    has("choices.md 7: the next options differ on that problem, not only in hue", s, regex=(r"not only (in )?hue|hue alone|more than hue",))
    has("choices.md 7: 'I like, I wish, what if' for giving and asking feedback, d.school, with the page marked secondary",
        s, "I like, I wish, what if", "d.school", "https://spin.atomicobject.com/i-like-i-wish-what-if/", "secondary")
    ctx.step("choices.md 7 keeps its table row for 'not nice'", "| \"not nice\"" in s)

    # 3. graphic.md section 6: leading for bilingual menus
    s = section(gra, 6)
    has("graphic.md 6: Kurdish 1.55 to 1.85 and Latin 1.2 to 1.45 leading, and the two ways out for a bilingual menu",
        s, "1.55 to 1.85", "1.2 to 1.45", "whole multiple", regex=(r"own grid", r"item and its price|price rows?"))
    has("graphic.md 6: says the rows that must meet (the item and its price) are the ones that line up", s,
        regex=(r"only the rows",))
    ctx.step("graphic.md 6 keeps the old 1.55 to 1.85 rule and the tells.mjs pointer",
             "tells.mjs" in s and s.count("1.55 to 1.85") >= 1)

    # 4. packaging.md section 6: allergens and net quantity
    s = section(pac, 6)
    has("packaging.md 6: the allergen list names its standard: the EU's 14 under 1169/2011 or the Gulf's GSO 2810:2025",
        s, "14", "1169/2011", "GSO 2810:2025", regex=(r"allergen",))
    has("packaging.md 6: the research could not read the Gulf list, and the client confirms with the importer or authority",
        s, regex=(r"GSO 2810[^\n]*could not (be )?read", r"allergen list[^\n]*confirm[^\n]*importer[^\n]*authority"))
    has("packaging.md 6: no 'mm by weight' rule for net quantity without its source and market; the usual table is the UK's",
        s, "mm by weight", "UK", regex=(r"net quantity", r"source", r"market"))
    has("packaging.md 6: the sources are marked secondary, with the legislation.gov.uk address for the UK table",
        s, "secondary", "legislation.gov.uk")
    ctx.step("packaging.md 6 keeps the Iraq paragraph (COSQC) and the 1.2 mm legibility floor",
             "COSQC" in s and "1.2 mm" in s)

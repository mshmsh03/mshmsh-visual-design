"""Three small points the 3.1.0 baseline builds got wrong, now written into the guidance:
the client's text is theirs to the last mark, a name is checked for local meanings, and a poem or a
culture night may take a calligraphic Kurdish face (only one that has every Sorani letter)."""
import re


def section(text, number):
    """The body of '## <number>. ...' up to the next '## ' heading, or '' when it is missing."""
    m = re.search(r"^## %d\. [^\n]*\n(.*?)(?=^## |\Z)" % number, text, re.S | re.M)
    return m.group(1) if m else ""


def run(ctx):
    refs = ctx.sd / "references"
    rtl = (refs / "rtl-kurdish-arabic.md").read_text(encoding="utf-8")
    ident = (refs / "identity.md").read_text(encoding="utf-8")
    cat = (refs / "catalogs.md").read_text(encoding="utf-8")

    words = section(rtl, 6).lower()
    ctx.step("rtl section 6: the client's punctuation and line breaks are theirs too",
             "punctuation" in words and "line break" in words and "digits" in words,
             "section 6 must name punctuation, line breaks and digits as part of the client's text")
    ctx.step("rtl section 6: a change the layout needs is shown both ways and asked, never made silently",
             "ask" in words and "both ways" in words and "mark silently" in words,
             "section 6 must say to show both ways, ask, and never change a mark silently")

    checks = section(rtl, 8).lower()
    ctx.step("rtl section 8: the client's text is compared with the piece character by character",
             "character by character" in checks and "text to check" in checks,
             "section 8 needs the character-by-character comparison and the DESIGN.md list")

    before = section(ident, 1).lower()
    ctx.step("identity section 1: the name is said aloud in the client's other languages",
             "aloud" in before and "sound like" in before and "local" in before,
             "section 1 needs a bullet on what the name and the picture mean locally")
    ctx.step("identity section 1: what nobody checked is written down, and a local speaker is asked",
             "ask" in before and "design.md" in before,
             "that bullet must say to ask a local speaker and to write down what was not checked")

    fonts = section(rtl, 2)
    low = fonts.lower()
    ctx.step("rtl section 2: a calligraphic face for poems and culture nights, checked before it is offered",
             "poem" in low and "calligraphic" in low and "glyph_check.py" in fonts and "punct-ar" in fonts,
             "section 2 needs the paragraph, with the glyph check and the punctuation set named")
    ctx.step("rtl section 2: never nastaliq for Sorani, and one display face per piece",
             "nastaliq" in low and "one display face" in low,
             "the same paragraph must forbid nastaliq and a second display face")

    # the families the paragraph names must be ones the catalog lists as covering every Sorani letter
    m = re.search(r"Safe display faces[^:]*:\s*([^.]+)\.", fonts)
    named = [n.strip() for n in re.split(r",| and ", m.group(1)) if n.strip()] if m else []
    safe = cat.split("**Cover every Sorani letter", 1)[-1].split("**Lack Kurdish letters", 1)[0]
    # exact family names from the first column of the safe table ("Aref Ruqaa" must not match "Aref Ruqaa Ink")
    listed = set()
    for ln in safe.splitlines():
        if ln.startswith("|") and not ln.startswith("|---"):
            listed.update(part.strip() for part in ln.split("|")[1].split(","))
    missing = [n for n in named if n not in listed]
    ctx.step("rtl section 2: every display face named is on the catalog's list that covers every Sorani letter",
             len(named) >= 3 and not missing,
             f"named {named}; not on catalogs.md section 4's safe list: {missing}")

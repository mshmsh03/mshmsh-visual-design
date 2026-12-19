"""3.3.0: the workflow uses the three new tools at the right steps, every job's review is written into
DESIGN.md and checked by `handoff.py review` (a poster as much as a logo package), and a big dark
ground is not left to black ink alone."""
import re
import shutil

TOOLS = ("cmyk.py", "handoff.py", "tells.mjs")

GOOD = ("# DESIGN.md: Shewi Shir poster\n\n## Review\nLook score: 16/20\n- Fixed: the date line was too tight.\n\n"
        "## Could not check\n- The printed colour of the ochre on the shop's paper.\n")
SKIPPED = ("## Review\nReview skipped: the client only asked to convert the file to CMYK.\n\n"
           "## Could not check\n- The printed colour.\n")
NO_REVIEW = "# DESIGN.md: a poster\n\n## Brief\n- A3 poster for a culture night.\n"
EMPTY_SKIP = "## Review\nReview skipped:\n\n## Could not check\n- The printed colour.\n"
NO_LIST = "## Review\nLook score: 15/20\n"

NEAR_BLACK = b"0.0784 0.0667 0.051 rg 0 0 283 170 re f\n"     # #14110D filling the page: a dark poster ground
OCHRE = b"0.851 0.6275 0.1804 rg 0 0 283 170 re f\n"          # #D9A02E


def under(text, heading):
    """The text under the first heading that starts with `heading`, up to the next heading as high or higher."""
    m = re.search(r"^(#{1,6}) " + re.escape(heading) + r"[^\n]*\n", text, re.M)
    if not m:
        return ""
    rest = text[m.end():]
    end = re.search(r"^#{1,%d} " % len(m.group(1)), rest, re.M)
    return rest[:end.start()] if end else rest


def stream(data, extra=b""):
    return b"<< %s/Length %d >>\nstream\n" % (extra, len(data)) + data + b"\nendstream"


def tiny_pdf(content, resources=b"<< >>", more=()):
    """A one-page PDF with an uncompressed content stream and a classic cross-reference table.
    `more` adds objects from number 5 on, for the page's resources to point at."""
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 283 170] /Contents 4 0 R /Resources %s >>" % resources,
            stream(content), *more]
    out = bytearray(b"%PDF-1.4\n")
    offs = []
    for i, body in enumerate(objs, 1):
        offs.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offs)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def run(ctx):
    skill = (ctx.sd / "SKILL.md").read_text(encoding="utf-8")
    readme = (ctx.root / "README.md").read_text(encoding="utf-8")
    log = (ctx.root / "CHANGELOG.md").read_text(encoding="utf-8")
    refs = ctx.sd / "references"
    review = (refs / "review.md").read_text(encoding="utf-8")
    printing = (refs / "print.md").read_text(encoding="utf-8")
    ident = (refs / "identity.md").read_text(encoding="utf-8")
    hp = ctx.sd / "scripts" / "handoff.py"
    cp = ctx.sd / "scripts" / "cmyk.py"
    w = ctx.out / "workflow"
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)

    # 1. The three tools are listed where the model and people look for them.
    m = re.search(r"^Scripts \(.*?(?=^Assets:)", skill, re.S | re.M)
    listed = m.group(0) if m else ""
    for tool in TOOLS:
        ctx.step(f"SKILL.md's script list has scripts/{tool}", f"- `scripts/{tool}" in listed,
                 f"add a line for scripts/{tool} under 'Scripts (run from this skill's folder ...)'")
        ctx.step(f"README's file table has a row for scripts/{tool}",
                 f"| `skills/mshmsh-visual-design/scripts/{tool}` |" in readme)
    top = re.search(r"^## (\d+)\.(\d+)\.(\d+)", log, re.M)
    ctx.step("the changelog's newest entry is 3.3.0 or later", bool(top) and tuple(map(int, top.groups())) >= (3, 3, 0),
             ".".join(top.groups()) if top else "no version heading")
    ctx.step("the 3.3.0 entry names the three new tools", all(t in under(log, "3.3.0") for t in TOOLS))

    # 2. Each workflow step calls the tool that belongs to it.
    brief = under(skill, "3. Brief").lower()
    ctx.step("step 3: an identity brief asks how big the client is, and handoff.py plan shows the package",
             "shop" in brief and "organisation" in brief and "handoff.py plan" in brief)
    direction = under(skill, "4. Direction").lower()
    ctx.step("step 4: a printed piece's colour options show what each colour prints as",
             "cmyk.py swatches" in direction and "prints as" in direction)
    rev = under(skill, "7. Review").lower()
    ctx.step("step 7: tells.mjs runs on every piece made in HTML", "tells.mjs" in rev)
    ctx.step("step 7: a logo is scored too", "logo" in rev and "too" in rev)
    ctx.step("step 7: the score (or a reasoned skip) and what could not be checked go into DESIGN.md",
             all(x in rev for x in ("design.md", "## review", "look score:", "review skipped:", "## could not check")))
    hand = under(skill, "8. Hand-off").lower()
    ctx.step("step 8: handoff.py check for a logo package, handoff.py review for every other job",
             "handoff.py check" in hand and "handoff.py review" in hand)
    ctx.step("step 8: a CMYK file is checked, and the client is told a model converted it and a proof decides",
             "cmyk.py check" in hand and "--cmyk" in hand and "model" in hand and "proof" in hand)

    r1 = under(review, "1. How a review runs").lower()
    ctx.step("review.md section 1: the review ends in DESIGN.md, checked by handoff.py review",
             all(x in r1 for x in ("design.md", "look score:", "could not check", "handoff.py review")))
    i1 = under(ident, "1. Before drawing").lower()
    ctx.step("identity.md section 1: the brief asks how big the client is (it sizes the hand-off)",
             "shop" in i1 and "organisation" in i1 and "handoff.py plan" in i1)

    # 3. `handoff.py review`: the review check for any job, not only a logo package.
    def review_of(text, name):
        p = w / name
        p.mkdir(parents=True, exist_ok=True)
        (p / "DESIGN.md").write_text(text, encoding="utf-8")
        r = ctx.py(hp, "review", p / "DESIGN.md")
        return r.returncode, r.stdout + r.stderr

    code, said = review_of(GOOD, "good")
    ctx.step("handoff.py review passes a DESIGN.md with a score and a could-not-check list, and repeats the score",
             code == 0 and "Look score: 16/20" in said, said)
    code, said = review_of(SKIPPED, "skipped")
    ctx.step("handoff.py review passes a skip that gives its reason", code == 0 and "Review skipped" in said, said)
    code, said = review_of(NO_REVIEW, "none")
    ctx.step("handoff.py review fails a DESIGN.md with no review, and says to score the look",
             code == 1 and "Look score" in said, said)
    code, said = review_of(EMPTY_SKIP, "empty-skip")
    ctx.step("handoff.py review fails a skip with no reason", code == 1, said)
    code, said = review_of(NO_LIST, "no-list")
    ctx.step("handoff.py review fails a score with no could-not-check list", code == 1 and "Could not check" in said, said)
    r = ctx.py(hp, "review", w / "good")
    ctx.step("handoff.py review also takes the project folder", r.returncode == 0, r.stdout + r.stderr)
    r = ctx.py(hp, "review", w / "nowhere" / "DESIGN.md")
    ctx.step("handoff.py review on a missing file says so in plain words (exit 2)",
             r.returncode == 2 and "DESIGN.md" in r.stdout + r.stderr, r.stdout + r.stderr)

    # 4. A big dark ground: the printer's rich black, text stays black ink alone.
    p3 = under(printing, "3. Type and colour").lower()
    ctx.step("print.md section 3: big dark areas take the printer's rich black, text and thin lines stay K only",
             "rich black" in p3 and "k only" in p3 and "flat dark grey" in p3)
    r = ctx.py(cp, "colours", "#14110D")
    ctx.step("cmyk.py colours names the rich black for a big area of a near-black",
             r.returncode == 0 and "rich black" in r.stdout.lower(), r.stdout + r.stderr)
    r = ctx.py(cp, "colours", "#D9A02E")
    ctx.step("cmyk.py colours says nothing about rich black for the ochre", "rich black" not in r.stdout.lower(), r.stdout)

    def convert(content, name, *extra):
        src, dst = w / f"{name}.pdf", w / f"{name}-cmyk.pdf"
        src.write_bytes(tiny_pdf(content))
        r = ctx.py(cp, "pdf", src, dst, *extra)
        return r.returncode, r.stdout + r.stderr

    code, said = convert(NEAR_BLACK, "dark-ground")
    ctx.step("cmyk.py pdf, after turning a near-black into K only, says a big dark area wants the printer's rich black",
             code == 0 and "rich black" in said.lower(), said)
    code, said = convert(NEAR_BLACK, "dark-ground-pinned", "--map", "#14110D=60,40,40,100")
    ctx.step("cmyk.py pdf adds no rich-black note when the black was pinned with --map",
             code == 0 and "rich black" not in said.lower(), said)
    code, said = convert(OCHRE, "ochre-ground")
    ctx.step("cmyk.py pdf adds no rich-black note when nothing became K only",
             code == 0 and "rich black" not in said.lower(), said)

    # 5. Found by the 3.3.0 check builds: Chrome writes a variable font file into a PDF as Type 3 fonts.
    text = b"BT /F1 24 Tf 20 60 Td <01> Tj ET\n"
    fonts = b"<< /Font << /F1 5 0 R >> >>"
    type3 = tiny_pdf(text, fonts, (
        b"<< /Type /Font /Subtype /Type3 /FontBBox [0 0 1000 1000] /FontMatrix [0.001 0 0 0.001 0 0] "
        b"/CharProcs << /g1 6 0 R >> /Encoding << /Type /Encoding /Differences [1 /g1] >> "
        b"/FirstChar 1 /LastChar 1 /Widths [500] >>",
        stream(b"500 0 d0\n")))
    truetype = tiny_pdf(text, fonts, (
        b"<< /Type /Font /Subtype /TrueType /BaseFont /AAAAAA+Amiri-Bold /FirstChar 1 /LastChar 1 /Widths [500] "
        b"/FontDescriptor 6 0 R >>",
        b"<< /Type /FontDescriptor /FontName /AAAAAA+Amiri-Bold /Flags 4 /FontBBox [0 0 1000 1000] /ItalicAngle 0 "
        b"/Ascent 800 /Descent -200 /CapHeight 700 /StemV 80 /FontFile2 7 0 R >>",
        stream(b"font", b"/Length1 4 ")))
    (w / "type3.pdf").write_bytes(type3)
    (w / "truetype.pdf").write_bytes(truetype)
    r = ctx.py(cp, "check", w / "type3.pdf")
    said = r.stdout + r.stderr
    ctx.step("cmyk.py check warns about Type 3 fonts and says to use static font files",
             r.returncode == 0 and "type 3" in said.lower() and "static" in said.lower(), said)
    r = ctx.py(cp, "check", w / "truetype.pdf")
    said = r.stdout + r.stderr
    ctx.step("cmyk.py check says nothing about Type 3 for a normally embedded font",
             r.returncode == 0 and "type 3" not in said.lower(), said)
    p4 = under(printing, "4. Building the files").lower()
    ctx.step("print.md section 4: print PDFs use static font files, because a variable file becomes Type 3",
             "static" in p4 and "type 3" in p4 and "instancer" in p4)

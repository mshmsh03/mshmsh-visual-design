"""handoff.py: a hand-off package sized to the client, and a review that must happen before it.

Packages are built here from file NAMES only (never from client files): the old 155-file bakery
package, a trimmed shop package, and whatever `plan` prints. Real client files are never copied.
"""
import json
import pathlib
import re
import shutil

SVG_OK = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>logo</title>'
          '<path d="M1 1h8v8H1z" fill="#c00"/></svg>')
SVG_TEXT = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
            '<text x="1" y="5" font-family="Beiruti">Rojhelat</text></svg>')
SVG_IMAGE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
             '<image href="data:image/png;base64,iVBORw0KGgo=" width="10" height="10"/></svg>')

GOOD = ("# DESIGN.md: Rojhelat\n\n## Review\nLook score: 14/20\n- Fixed: the stamp ring was thin.\n\n"
        "## Could not check\n- Print colour on the real sign and the real bags.\n")
PLAIN = "Step 7 of the workflow (review) wasn't done"


def pdf(pages=1, font=None):
    """A tiny PDF with the given number of pages. font: None (outlined), 'embedded' or 'unembedded'."""
    kids = " ".join(f"{3 + i} 0 R" for i in range(pages))
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>"]
    objs += ["<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 100] >>"] * pages
    if font:
        n = len(objs) + 1
        objs.append(f"<< /Type /Font /Subtype /TrueType /BaseFont /ABCDEF+Beiruti"
                    + (f" /FontDescriptor {n + 1} 0 R >>" if font == "embedded" else " >>"))
        if font == "embedded":
            objs.append(f"<< /Type /FontDescriptor /FontName /ABCDEF+Beiruti /FontFile2 {n + 2} 0 R >>")
            objs.append("<< /Length 4 >>\nstream\nabcd\nendstream")
    body = "%PDF-1.4\n" + "".join(f"{i + 1} 0 obj\n{o}\nendobj\n" for i, o in enumerate(objs)) + "%%EOF\n"
    return body.encode("latin-1")


def build(dest, names, guide_pages=3):
    """Make empty-in-spirit files from relative paths. SVGs are real, PDFs minimal, the rest a few bytes."""
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    for rel in names:
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        low = rel.lower()
        if low.endswith(".svg"):
            p.write_text(SVG_OK, encoding="utf-8")
        elif low.endswith(".pdf"):
            is_guide = "guide" in low
            p.write_bytes(pdf(guide_pages if is_guide else 1, "embedded" if is_guide else None))
        else:
            p.write_bytes(b"x" * 8)
    return dest


def lines_of(path):
    return [x for x in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def tree_to_files(text):
    """Read the folder tree `plan` prints (two spaces per level, folders end in /) into relative paths."""
    files, stack = [], []
    block = text.split("\n\n")[0]
    for line in block.splitlines():
        depth = (len(line) - len(line.lstrip(" "))) // 2
        name = line.strip()
        del stack[depth:]
        if name.endswith("/"):
            stack.append(name[:-1])
        else:
            files.append("/".join(stack[1:] + [name]))
    return files


def run(ctx):
    hp = ctx.sd / "scripts" / "handoff.py"
    fx = ctx.root / "tests" / "fixtures" / "handoff"
    w = ctx.out / "handoff"
    shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)

    def say(*a):
        r = ctx.py(hp, *a)
        return r, r.stdout + r.stderr

    ctx.step("handoff.py exists", hp.exists())

    def project(name, names, design=GOOD, guide_pages=3, pkg="pkg"):
        """A project folder: DESIGN.md next to the package folder, as the skill's projects have it."""
        proj = w / name
        build(proj / pkg, names, guide_pages)
        if design is not None:
            (proj / "DESIGN.md").write_text(design, encoding="utf-8")
        return proj / pkg

    old = lines_of(fx / "old-bakery-package.txt")
    shop = lines_of(fx / "shop-package.txt")
    ctx.step(f"the old package fixture is the 155 names it should be ({len(old)})", len(old) == 155)

    # ---- the size is required -------------------------------------------------------------
    ask = "Tell me the size of the client: shop, business or organisation"
    for cmd in (("plan",), ("check", str(w))):
        r, o = say(*cmd)
        ctx.step(f"`{cmd[0]}` without --size asks for it, in plain words", r.returncode == 2 and ask in o, o)
    r, o = say("plan", "--size", "huge")
    ctx.step("an unknown size gets the same question", r.returncode == 2 and ask in o, o)

    # ---- plan -----------------------------------------------------------------------------
    plans, texts = {}, {}
    for size in ("shop", "business", "organisation"):
        r, o = say("plan", "--size", size, "--name", "rojhelat")
        texts[size] = r.stdout
        plans[size] = tree_to_files(r.stdout) if r.returncode == 0 else []
    n = {s: len(p) for s, p in plans.items()}
    ctx.step(f"plan: shop about 25 to 40 files, business 60 to 90, organisation 120 to 170 ({n})",
             25 <= n["shop"] <= 40 and 60 <= n["business"] <= 90 and 120 <= n["organisation"] <= 170)
    ctx.step("plan: each size has more files than the one before",
             n["shop"] < n["business"] < n["organisation"])
    ctx.step("plan: every file is named for the client and says what it is (rojhelat-primary-black.svg)",
             "rojhelat-primary-black.svg" in "".join(plans["shop"]) or any(
                 p.endswith("rojhelat-primary-black.svg") for p in plans["shop"]))
    ctx.step("plan: the shop tree has no duplicate names inside a folder",
             len(plans["shop"]) == len(set(plans["shop"])))
    shop_txt = texts["shop"]
    ctx.step("plan: the shop tree has a folder for the owner, the sign maker, the printer and online use",
             all(re.search(k, shop_txt, re.I) for k in ("owner", "sign-maker", "printer", "online|digital")), shop_txt)
    ctx.step("plan: says a guide of 2 to 4 pages for a shop, 6 to 10 for a business, 12 to 20 for an organisation",
             re.search(r"2 to 4 pages", shop_txt) and re.search(r"6 to 10 pages", texts["business"])
             and re.search(r"12 to 20 pages", texts["organisation"]), shop_txt)
    ctx.step("plan: says a client who asked for more gets more, and that the reason goes in DESIGN.md",
             "asked for more" in shop_txt and "DESIGN.md" in shop_txt, shop_txt)
    ctx.step("plan: nothing but the tree and that note (no chatter before the tree)",
             shop_txt.lstrip().startswith("rojhelat-handoff/"), shop_txt[:200])
    r, o = say("plan", "--size", "shop", "--name", "rojhelat", "--json")
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = {}
    ctx.step("plan --json parses and lists the same files as the tree",
             r.returncode == 0 and sorted(data.get("files", [])) == sorted(plans["shop"]) and data.get("size") == "shop", o)

    # ---- check: the old package and the trimmed one ----------------------------------------
    p_old = project("old", old, guide_pages=10)
    r, o = say("check", p_old, "--size", "shop")
    ctx.step("the old 155-file package fails `check --size shop` for being over budget",
             r.returncode == 1 and "155" in o, o)
    ctx.step("... and it names the over-full folder (01-logo/primary) and says what to keep",
             "01-logo/primary" in o.replace("\\", "/") and re.search(r"keep|fewer|remove", o, re.I), o)
    ctx.step("... and says it is the same logo again and again, with the folder named",
             re.search(r"again|same|copies|duplicate", o, re.I) is not None, o)
    r, o = say("check", p_old, "--size", "shop", "--allow-over", "client asked for every colour")
    ctx.step("--allow-over \"reason\" lets the old package pass and prints the reason so it can be logged",
             r.returncode == 0 and "client asked for every colour" in o and "DESIGN.md" in o, o)
    r, o = say("check", p_old, "--size", "organisation")
    ctx.step("the old package fits an organisation's budget (its 10-page guide is short for one: a warning)",
             "over budget" not in o.lower() and r.returncode == 0, o)

    p_shop = project("shop", shop)
    r, o = say("check", p_shop, "--size", "shop")
    ctx.step("the trimmed shop package passes", r.returncode == 0, o)
    r, o = say("check", p_shop, "--size", "shop", "--json")
    try:
        rep = json.loads(r.stdout)
    except ValueError:
        rep = {}
    ctx.step("check --json parses, with ok, size, files, errors, warnings and the guide's pages",
             r.returncode == 0 and rep.get("ok") is True and rep.get("size") == "shop"
             and rep.get("files") == len(shop) and rep.get("errors") == [] and "warnings" in rep
             and rep.get("guide_pages") == 3, o)
    r, o = say("check", project("old2", old, guide_pages=10), "--size", "shop", "--json")
    try:
        rep = json.loads(r.stdout)
    except ValueError:
        rep = {}
    ctx.step("check --json on the old package: ok is false and an over-budget entry names the folder",
             r.returncode == 1 and rep.get("ok") is False and any("01-logo" in x for x in rep.get("over", [])), o)

    # the project folder itself can be given (DESIGN.md inside it, package in the one folder beside it)
    proj_only = w / "shop"
    r, o = say("check", proj_only, "--size", "shop")
    ctx.step("giving the project folder (with DESIGN.md and one package folder) works too", r.returncode == 0, o)
    # DESIGN.md inside the package folder itself
    p_in = project("shop-in", shop, design=None)
    (p_in / "DESIGN.md").write_text(GOOD, encoding="utf-8")
    r, o = say("check", p_in, "--size", "shop")
    ctx.step("DESIGN.md inside the package folder is found, and is not counted as a file",
             r.returncode == 0, o)
    # hidden folders (.design-options) hold scratch work, not the hand-off
    p_hid = project("shop-hidden", shop)
    for i in range(60):
        f = p_hid / ".design-options" / "01" / f"opt-{i}.svg"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(SVG_TEXT, encoding="utf-8")
    r, o = say("check", p_hid, "--size", "shop")
    ctx.step("hidden folders such as .design-options are ignored", r.returncode == 0, o)
    # work folders beside the package (the 3.3.0 logo build had _build and _fonts next to its package)
    p_work = w / "shop-work"
    build(p_work / "rojhelat-handoff", shop)
    (p_work / "DESIGN.md").write_text(GOOD, encoding="utf-8")
    for folder, count in (("_build", 30), ("_fonts", 14), ("src", 6)):
        for i in range(count):
            f = p_work / folder / f"file-{i}.txt"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x", encoding="utf-8")
    r, o = say("check", p_work, "--size", "shop")
    ctx.step("a project folder with work folders beside the package (_build, _fonts, src): only <brand>-handoff is checked",
             r.returncode == 0 and "rojhelat-handoff" in o, o)
    p_any = w / "shop-any-name"
    build(p_any / "logo-package", shop)
    (p_any / "DESIGN.md").write_text(GOOD, encoding="utf-8")
    for i in range(30):
        f = p_any / "_build" / f"step-{i}.py"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x", encoding="utf-8")
    r, o = say("check", p_any, "--size", "shop")
    ctx.step("a package with any name beside a _build folder is found: work folders (_ and .) are set aside",
             r.returncode == 0 and "logo-package" in o, o)
    p_two = w / "shop-two"
    build(p_two / "logo-files", shop)
    (p_two / "DESIGN.md").write_text(GOOD, encoding="utf-8")
    for i in range(6):
        f = p_two / "src" / f"piece-{i}.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x", encoding="utf-8")
    r, o = say("check", p_two, "--size", "shop")
    ctx.step("when it can't tell which folder is the package, check says what it counted and how to point at the package",
             "logo-files" in o and "src" in o and "give me" in o.lower(), o)

    # ---- check: the same mark again and again, with the folder under budget ----------------
    dup = project("dup", shop + ["logo-files/rojhelat-primary-black-512.png", "logo-files/rojhelat-primary-black-2048.png",
                                 "logo-files/rojhelat-primary-black-email.jpg"])
    r, o = say("check", dup, "--size", "shop")
    ctx.step("the same mark in too many formats fails even when the folder is not full, and names the folder",
             r.returncode == 1 and "logo-files" in o and "rojhelat-primary-black" in o, o)

    # ---- check: the total and each person's share, one at a time -----------------------------
    def padded(extra):
        """The trimmed shop package plus extra files with their own names (so no logo is repeated)."""
        return shop + [f"{folder}/extra-{i}.{ext}" for folder, count, ext in extra for i in range(count)]

    full = [("logo-files", 8, "png"), ("for-the-sign-maker", 2, "pdf"), ("for-the-printer", 4, "pdf"),
            ("online", 4, "png"), ("guide", 1, "txt"), ("fonts", 2, "txt"), ("examples", 2, "png"), (".", 1, "txt")]
    r, o = say("check", project("all-full", padded(full)), "--size", "shop")
    ctx.step("every folder within its share but too many files in all: fails on the total, and says the count",
             r.returncode == 1 and "The package has 42 files" in o, o)
    r, o = say("check", project("one-full", padded([("logo-files", 14, "png")])), "--size", "shop")
    ctx.step("one folder over its share while the total is fine fails and names the folder",
             r.returncode == 1 and "logo-files" in o and "Too many files for the owner" in o and "32 files" in o, o)

    # ---- check: must-haves -----------------------------------------------------------------
    def without(*frag):
        return [x for x in shop if not any(f in x for f in frag)]

    for label, frag, word in (("a sign maker's folder", ("for-the-sign-maker",), "sign"),
                              ("a printer's folder", ("for-the-printer",), "printer"),
                              ("an avatar", ("avatar",), "avatar"),
                              ("a README", ("README.txt",), "README")):
        r, o = say("check", project("no-" + word, without(*frag)), "--size", "shop")
        ctx.step(f"a shop package without {label} fails and says what to add",
                 r.returncode == 1 and word.lower() in o.lower() and re.search(r"add|put|make", o, re.I), o)
    r, o = say("check", project("no-stamp", without("stamp")), "--size", "shop")
    ctx.step("no stamp file is a warning only (the brief may not need one)",
             r.returncode == 0 and "stamp" in o.lower(), o)
    r, o = say("check", project("no-note", without("READ-ME")), "--size", "shop")
    ctx.step("no note in the sign maker's or printer's folder is a warning only",
             r.returncode == 0 and re.search(r"note", o, re.I), o)
    r, o = say("check", project("no-guide", without("guide")), "--size", "shop")
    ctx.step("no guide is a warning for a shop", r.returncode == 0 and "guide" in o.lower(), o)
    r, o = say("check", project("no-guide-b", without("guide")), "--size", "business")
    ctx.step("no guide is an error for a business", r.returncode == 1 and "guide" in o.lower(), o)

    # ---- check: real vectors and fonts -----------------------------------------------------
    live = project("live", shop)
    (live / "for-the-sign-maker" / "rojhelat-primary-black.svg").write_text(SVG_TEXT, encoding="utf-8")
    r, o = say("check", live, "--size", "shop")
    ctx.step("an SVG with live text fails, names the file and says to outline the text",
             r.returncode == 1 and "rojhelat-primary-black.svg" in o and "outline" in o.lower(), o)
    r, o = say("check", live, "--size", "shop", "--allow-over", "whatever")
    ctx.step("--allow-over does not excuse live text", r.returncode == 1, o)
    img = project("img", shop)
    (img / "logo-files" / "rojhelat-primary-white.svg").write_text(SVG_IMAGE, encoding="utf-8")
    r, o = say("check", img, "--size", "shop")
    ctx.step("an SVG that is really a bitmap is a warning, not an error",
             r.returncode == 0 and re.search(r"bitmap|picture|raster", o, re.I) and "rojhelat-primary-white.svg" in o, o)
    uf = project("unembedded", shop)
    (uf / "for-the-printer" / "rojhelat-bag-front-CMYK.pdf").write_bytes(pdf(1, "unembedded"))
    r, o = say("check", uf, "--size", "shop")
    ctx.step("a printer's PDF with a font that is not inside it fails, names the file and says to outline",
             r.returncode == 1 and "rojhelat-bag-front-CMYK.pdf" in o and re.search(r"outline", o, re.I), o)
    em = project("embedded-art", shop)
    (em / "for-the-printer" / "rojhelat-bag-front-CMYK.pdf").write_bytes(pdf(1, "embedded"))
    r, o = say("check", em, "--size", "shop")
    ctx.step("a logo PDF with its font embedded passes, with a warning that the text is not outlined",
             r.returncode == 0 and re.search(r"outline", o, re.I), o)
    gu = project("guide-unembedded", shop)
    (gu / "guide" / "rojhelat-brand-guide.pdf").write_bytes(pdf(3, "unembedded"))
    r, o = say("check", gu, "--size", "shop")
    ctx.step("the guide PDF must have its fonts inside it too", r.returncode == 1 and "rojhelat-brand-guide.pdf" in o, o)

    # ---- check: the guide's pages ------------------------------------------------------------
    r, o = say("check", project("guide9", shop, guide_pages=9), "--size", "shop")
    ctx.step("a 9-page guide is too long for a shop: fails and says pages",
             r.returncode == 1 and "9 pages" in o, o)
    r, o = say("check", project("guide1", shop, guide_pages=1), "--size", "shop")
    ctx.step("a 1-page guide is a warning for a shop (too short to hold the rules)",
             r.returncode == 0 and re.search(r"1 page", o), o)
    r, o = say("check", project("guide3", shop, guide_pages=4), "--size", "shop")
    ctx.step("a 4-page guide is fine for a shop", r.returncode == 0, o)

    # ---- check: the review is required ------------------------------------------------------
    def verdict(label, design, ok, needle=None):
        r, o = say("check", project("d-" + re.sub(r"[^a-z0-9]+", "-", label.lower())[:40], shop, design=design), "--size", "shop")
        good = (r.returncode == 0) if ok else (r.returncode == 1 and (needle is None or needle.lower() in o.lower()))
        ctx.step(f"DESIGN.md {label}", good, o)

    verdict("without a Review section fails with the plain sentence",
            "# D\n\n## Could not check\n- print colour\n", False, PLAIN)
    verdict("with `Look score: 14/20` passes", GOOD, True)
    verdict("with a bare `14/20` line passes",
            GOOD.replace("Look score: 14/20", "14/20"), True)
    verdict("with `Review skipped: it is a stamp only` passes",
            GOOD.replace("Look score: 14/20", "Review skipped: it is a stamp only"), True)
    verdict("with `Review skipped:` and no reason fails",
            GOOD.replace("Look score: 14/20", "Review skipped:"), False, PLAIN)
    verdict("with a score above 20 fails", GOOD.replace("14/20", "25/20"), False, PLAIN)
    verdict("with a Review heading and nothing in it fails",
            "# D\n\n## Review\n\n## Could not check\n- print colour\n", False, PLAIN)
    verdict("without the could-not-check list fails and says what is missing",
            "# D\n\n## Review\nLook score: 14/20\n", False, "could not check")
    verdict("with an empty could-not-check list fails",
            GOOD.split("## Could not check")[0] + "## Could not check\n-\n", False, "could not check")
    verdict("with the could-not-check list inside the hand-off section passes",
            "# D\n\n## Review\nLook score: 9/20\n\n## Hand-off\n### Could not check\n- the stamp on real paper\n", True)
    verdict("with `Could not check:` written on one line passes",
            "# D\n\n## Review\nLook score: 9/20\n\n## Hand-off\n**Could not check:** the stamp on real paper\n", True)
    r, o = say("check", project("d-none", shop, design=None), "--size", "shop")
    ctx.step("no DESIGN.md at all fails and says to make one", r.returncode == 1 and "DESIGN.md" in o, o)
    r, o = say("check", project("d-none2", shop, design=None), "--size", "shop", "--allow-over", "x")
    ctx.step("--allow-over does not excuse a missing review", r.returncode == 1, o)

    # ---- the template carries both sections, empty, so a fresh project fails until they are filled
    tpl = (ctx.sd / "assets" / "DESIGN-template.md").read_text(encoding="utf-8")
    ctx.step("DESIGN-template.md has a Review section and a Could not check section",
             re.search(r"^## Review", tpl, re.M) and re.search(r"^## Could not check", tpl, re.M))
    r, o = say("check", project("d-template", shop, design=tpl), "--size", "shop")
    ctx.step("a project still holding the template's empty Review and Could-not-check fails",
             r.returncode == 1 and PLAIN in o, o)
    filled = tpl.replace("Look score: _/20", "Look score: 15/20")
    filled = re.sub(r"(## Could not check[^\n]*\n)-?", r"\1- print colour on the real sign", filled, count=1)
    r, o = say("check", project("d-template-filled", shop, design=filled), "--size", "shop")
    ctx.step("the same template with a score and one could-not-check line passes", r.returncode == 0, o)

    # ---- the round trip: build the folder from `plan` and it passes -----------------------------
    for size in ("shop", "business", "organisation"):
        pk = project("plan-" + size, plans[size], guide_pages={"shop": 3, "business": 8, "organisation": 15}[size])
        r, o = say("check", pk, "--size", size)
        ctx.step(f"round trip: a folder built from `plan --size {size}` passes `check --size {size}`", r.returncode == 0, o)
        if size != "shop":
            r, o = say("check", pk, "--size", "shop")
            ctx.step(f"a {size}-sized package is too much for a shop", r.returncode == 1, o)
    # the guide's pages are checked per size
    r, o = say("check", project("plan-b-short", plans["business"], guide_pages=2), "--size", "business")
    ctx.step("a 2-page guide is a warning for a business", r.returncode == 0 and re.search(r"2 pages?", o), o)

    # ---- the guidance the skill gives -------------------------------------------------------
    ident = (ctx.sd / "references" / "identity.md").read_text(encoding="utf-8")
    sec9 = ident.split("## 9. ")[1].split("## 10. ")[0]
    ctx.step("identity.md section 9 gives the shop first, then business, then organisation, and names handoff.py",
             sec9.find("shop") != -1 and sec9.find("shop") < sec9.find("business") < sec9.find("organisation")
             and "handoff.py" in sec9)
    ctx.step("identity.md section 9 keeps the naming rule and 'vector is the source of truth'",
             "source of truth" in sec9 and "hawraman-primary-black" in sec9)
    sec8 = ident.split("## 8. ")[1].split("## 9. ")[0]
    ctx.step("identity.md section 8 gives page counts by size", all(x in sec8 for x in ("2 to 4", "6 to 10", "12 to 20")))
    sec11 = ident.split("## 11. ")[1]
    ctx.step("identity.md section 11 checks that the package fits the client's size and the review (step 7) was done",
             re.search(r"size", sec11, re.I) and "step 7" in sec11 and "handoff.py" in sec11)
    pr = (ctx.sd / "references" / "print.md").read_text(encoding="utf-8")
    sec7 = pr.split("## 7. ")[1]
    ctx.step("print.md section 7 says who gets which file (sign maker, printer, owner)",
             all(re.search(x, sec7, re.I) for x in ("sign maker", "printer", "owner", "stamp")))

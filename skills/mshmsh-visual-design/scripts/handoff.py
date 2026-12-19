#!/usr/bin/env python3
"""A hand-off package sized to the client, and a check that the review step was done.

  python handoff.py plan  --size shop|business|organisation [--name rojhelat] [--json]
  python handoff.py check <project folder> --size shop [--allow-over "reason"] [--json]
  python handoff.py review <DESIGN.md or the project folder>
  python handoff.py pdf <file.pdf> [--bleed MM] [--json]
  python handoff.py ppi --px 4000x3000 --mm 841x594 --distance 2 [--json]

`plan` prints the folder tree to build. `check` looks at the delivered folder and DESIGN.md:
file count against the size's budget, the files each person needs, real vectors, fonts in PDFs,
the guide's page count, and that DESIGN.md holds a Review and a "Could not check" list.
`review` checks only that last part, for any job that is not a logo package (a poster, a label, a post).
`pdf` says in one plain line what a finished PDF really is (RGB or CMYK, PDF/X or not), its page size, whether
it has TrimBox, BleedBox and an output intent, and whether the fonts are inside; then the questions to ask the
print shop. `ppi` says whether a picture has enough pixels for its printed size and viewing distance.
Exit 0 = fine, 1 = something to fix, 2 = bad command. Python 3.8+, standard library only.
"""
import argparse
import json
import pathlib
import re
import sys
import zlib

SIZES = ("shop", "business", "organisation")
ASK = "Tell me the size of the client: shop, business or organisation"
STEP7 = "Step 7 of the workflow (review) wasn't done"

OWNER, SIGN, PRINTER, ONLINE, GUIDE, FONTS, EXAMPLES = (
    "01-for-the-owner", "02-for-the-sign-maker", "03-for-the-printer", "04-for-online",
    "05-guide", "06-fonts", "07-examples")

# Guide pages, total files and files per folder-role that a client of each size can use. The role
# budgets leave a little room above what `plan` makes; the old tree's folders fit the organisation.
GUIDE_PAGES = {"shop": (2, 4), "business": (6, 10), "organisation": (12, 20)}
TOTAL = {"shop": 40, "business": 90, "organisation": 160}
ROLE_MAX = {
    "shop": {"owner": 14, "sign": 6, "printer": 7, "online": 7, "guide": 2, "fonts": 2, "root": 2, "other": 2},
    "business": {"owner": 30, "sign": 9, "printer": 14, "online": 14, "guide": 3, "fonts": 3, "root": 2, "other": 8},
    "organisation": {"owner": 100, "sign": 20, "printer": 35, "online": 20, "guide": 4, "fonts": 8,
                     "root": 2, "other": 30},
}
# The same mark in more file types than this, in one folder, is the same logo again and again.
SAME_MARK_MAX = {"shop": 2, "business": 3, "organisation": 5}

# Which job a folder does, read from its name so that other folder names still work.
ROLE_WORDS = [
    ("sign", ("sign",)), ("printer", ("printer", "bag", "print")), ("online", ("digital", "online", "social", "web")),
    ("guide", ("guide",)), ("fonts", ("font",)), ("owner", ("logo", "owner")),
]
WHO = {"owner": "the owner", "sign": "the sign maker", "printer": "the printer", "online": "online use",
       "guide": "the guide", "fonts": "the fonts", "root": "the top folder", "other": "the examples"}
KEEP = {
    "owner": "Keep the logo in full colour, one colour black and white: an SVG (any size) and one PNG each.",
    "sign": "Keep the full-colour and the one-colour files as vectors, plus a plain note.",
    "printer": "Keep the bag file, the one-colour stamp and a plain note.",
    "online": "Keep the avatar, the favicon and the app icons.",
    "guide": "Keep the guide PDF only.",
    "fonts": "Keep one short file that names the fonts and their licences.",
    "root": "Keep one README at the top.",
    "other": "Keep a few pictures of the logo in use.",
}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "brand"


# ---------------------------------------------------------------- plan

def plan_files(size, name="brand"):
    """Relative paths (inside <name>-handoff/) to produce for this size of client."""
    n = slug(name)
    f = ["README.txt"]

    def put(folder, *files):
        f.extend(f"{folder}/{x}" for x in files)

    def logo_set(marks, colours, png_sizes):
        out = []
        for m in marks:
            for c in colours:
                out.append(f"{n}-{m}-{c}.svg")
                out.extend(f"{n}-{m}-{c}-{s}.png" for s in png_sizes)
        return out

    def sign_set(marks, colours):
        out = []
        for m in marks:
            for c in colours:
                out += [f"{n}-{m}-{c}.svg", f"{n}-{m}-{c}-CMYK.pdf"]
        return out + ["READ-ME-sign-maker.txt"]

    bag = [f"{n}-bag-front-CMYK.pdf", f"{n}-bag-front-one-ink.pdf",
           f"{n}-stamp-45mm-black-positive.pdf", f"{n}-stamp-45mm-black-positive.svg"]
    icons = ["favicon.ico", "favicon.svg", "apple-touch-icon-180.png", "icon-192.png", "icon-512.png"]
    if size == "shop":
        put(OWNER, *logo_set(("primary", "compact"), ("fullcolour", "black", "white"), (1024,)))
        put(SIGN, *sign_set(("primary",), ("fullcolour", "black")))
        put(PRINTER, *bag, "READ-ME-printer.txt")
        put(ONLINE, f"{n}-avatar-1080.png", *icons)
        put(GUIDE, f"{n}-brand-guide.pdf")
        put(FONTS, "fonts-and-licences.txt")
    elif size == "business":
        marks = ("primary", "compact", "smallest")
        put(OWNER, *logo_set(marks, ("fullcolour", "black", "white", "onbrand"), (1024,)),
            f"{n}-primary-fullcolour-email.jpg")
        put(SIGN, *sign_set(("primary",), ("fullcolour", "black", "white")))
        put(PRINTER, *[f"{n}-{m}-{c}-CMYK.pdf" for m in marks for c in ("fullcolour", "black")],
            *bag, "READ-ME-printer.txt")
        put(ONLINE, *[f"{n}-avatar-{x}-1080.png" for x in ("light", "dark", "brand")], *icons,
            "favicon-48.png", f"{n}-social-cover-1500x500.png", f"{n}-share-card-1200x630.png")
        put(GUIDE, f"{n}-brand-guide.pdf", f"{n}-colour-values.txt")
        put(FONTS, "fonts-and-licences.txt")
        put(EXAMPLES, "applications-board.png", "mockup-sign.png", "mockup-bag.png", "mockup-stamp.png")
    else:
        marks = ("primary", "horizontal", "compact", "smallest")
        colours = ("fullcolour", "black", "white", "onbrand")
        put(OWNER, *logo_set(marks, colours, (512, 1024, 2048)), *[f"{n}-{m}-fullcolour-email.jpg" for m in marks])
        put(SIGN, *sign_set(("primary", "horizontal"), colours))
        put(PRINTER, *[f"{n}-{m}-{c}-CMYK.pdf" for m in marks for c in colours], *bag,
            f"{n}-stamp-30mm-black-positive.pdf", "READ-ME-printer.txt")
        put(ONLINE, *[f"{n}-avatar-{x}-1080.png" for x in ("light", "dark", "brand")], *icons,
            "favicon-48.png", f"{n}-social-cover-1500x500.png", f"{n}-share-card-1200x630.png",
            f"{n}-email-signature.png", f"{n}-whatsapp-profile-640.png")
        put(GUIDE, f"{n}-brand-guide.pdf", f"{n}-brand-guide-source.html", f"{n}-colour-values.txt")
        put(FONTS, "fonts-and-licences.txt")
        put(EXAMPLES, "applications-board.png", "mockup-sign.png", "mockup-bag.png", "mockup-stamp.png",
            "mockup-card.png", "mockup-vehicle.png", "mockup-shopfront.png", "mockup-packaging.png")
    return f


def tree_text(size, name):
    root = f"{slug(name)}-handoff"
    lines = [f"{root}/"]
    shown = set()
    for rel in plan_files(size, name):
        parts = rel.split("/")
        for depth in range(len(parts) - 1):
            key = tuple(parts[:depth + 1])
            if key not in shown:
                shown.add(key)
                lines.append("  " * (depth + 1) + parts[depth] + "/")
        lines.append("  " * len(parts) + parts[-1])
    lo, hi = GUIDE_PAGES[size]
    count = len(plan_files(size, name))
    lines += ["", f"A {size} hand-off is about {count} files, with a guide of {lo} to {hi} pages.",
              "A client who asked for more gets more: write what they asked for, and why, in DESIGN.md.",
              f"Put DESIGN.md next to the {root}/ folder, not inside it."]
    return "\n".join(lines)


def cmd_plan(a):
    files = plan_files(a.size, a.name)
    if a.json:
        print(json.dumps({"size": a.size, "name": slug(a.name), "root": f"{slug(a.name)}-handoff",
                          "files": files, "guide_pages": list(GUIDE_PAGES[a.size]),
                          "budget": TOTAL[a.size]}, indent=1))
    else:
        print(tree_text(a.size, a.name))
    return 0


# ---------------------------------------------------------------- check

def role_of(folder):
    low = folder.lower()
    if not low:
        return "root"
    for role, words in ROLE_WORDS:
        # A word counts at the start of a name part, so "design" never reads as "sign".
        if any(re.search(r"(?<![a-z])" + w, low) for w in words):
            return role
    return "other"


def file_role(rel):
    return role_of(rel.rsplit("/", 1)[0] if "/" in rel else "")


def stem_of(filename):
    """The mark and colour without the file type or the size: rojhelat-primary-black-1024.png -> rojhelat-primary-black."""
    s = filename.rsplit(".", 1)[0].lower()
    while True:
        t = re.sub(r"-(\d+|cmyk|rgb|email)$", "", s)
        if t == s:
            return s
        s = t


def visible_files(pkg):
    out = []
    for p in sorted(pkg.rglob("*")):
        rel = p.relative_to(pkg)
        if not p.is_file() or any(x.startswith(".") for x in rel.parts) or p.name == "DESIGN.md":
            continue
        out.append(rel.as_posix())
    return out


def package_candidates(folder):
    """In a project folder (one with DESIGN.md), the folders that could be the package: work folders
    (names starting with _ or ., such as _build or .design-options) are set aside."""
    if not (folder / "DESIGN.md").exists():
        return []
    return sorted(d for d in folder.iterdir() if d.is_dir() and not d.name.startswith((".", "_")))


def find_package(folder):
    """The folder with the logo files. In a project folder that is the one named like `<brand>-handoff`
    (what `plan` makes), or the only folder left once the work folders are set aside."""
    subs = package_candidates(folder)
    named = [d for d in subs if d.name.lower().endswith("-handoff")]
    if len(named) == 1:
        return named[0]
    if len(subs) == 1:
        return subs[0]
    return folder


def section(text, heading_re):
    """Text under the first heading that matches, up to the next heading as high or higher. None if absent."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    m = re.search(r"^(#{1,6})[ \t]+" + heading_re + r".*$", text, re.M | re.I)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{1,%d}[ \t]+\S" % len(m.group(1)), rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def read_review(design):
    """(found, detail): does DESIGN.md hold a score or a reasoned skip, and a could-not-check list?"""
    problems = []
    rev = section(design, r"Review\b")
    verdict = None
    if rev is not None:
        m = re.search(r"^[ \t]*(?:[-*][ \t]*)?(?:\*\*)?Look score(?:\*\*)?:?[ \t]*(\d{1,2})[ \t]*/[ \t]*20", rev, re.M | re.I) \
            or re.search(r"^[ \t]*(?:[-*][ \t]*)?(\d{1,2})[ \t]*/[ \t]*20\b", rev, re.M)
        if m and int(m.group(1)) <= 20:
            verdict = "Look score: %s/20" % m.group(1)
        else:
            m = re.search(r"^[ \t]*(?:[-*][ \t]*)?Review skipped:[ \t]*(\S[^\n]*)", rev, re.M | re.I)
            if m:
                verdict = "Review skipped: " + m.group(1).strip()
    if verdict is None:
        problems.append(STEP7 + ': DESIGN.md has no "## Review" with a line "Look score: N/20" '
                        '(or "Review skipped: " and the reason). Score the look with review.md, then write it down.')
    cnc = section(design, r"Could(?:n't| not) check")
    listed = cnc is not None and any(len(re.sub(r"^[\s\-*]+", "", x).strip()) >= 3 for x in cnc.splitlines())
    if not listed:
        inline = re.search(r"^[ \t]*(?:[-*][ \t]*)?(?:\*\*)?Could(?:n't| not) check(?:\*\*)?:[ \t]*\S", design, re.M | re.I)
        listed = bool(inline)
    if not listed:
        problems.append(STEP7 + ': DESIGN.md has no "Could not check" list, or it is empty. Write what you '
                        'could not check (print colour, the sign material, a scan in the shop) under "## Could not check".')
    return verdict, problems


def pdf_facts(path):
    b = path.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![A-Za-z])", b))
    if not pages:
        counts = [int(x) for x in re.findall(rb"/Count\s+(\d+)", b)]
        pages = max(counts) if counts else 0
    fonts = bool(re.search(rb"/Type\s*/Font(?![A-Za-z])", b) or re.search(rb"/BaseFont\b", b))
    return {"pages": pages, "fonts": fonts, "embedded": bool(re.search(rb"/FontFile\d?(?![A-Za-z])", b))}


def plural(n, word):
    return "%d %s%s" % (n, word, "" if n == 1 else "s")


def check(folder, size, allow_over=None):
    pkg = find_package(folder)
    files = visible_files(pkg)
    errors, over, warnings = [], [], []
    subs = package_candidates(folder)
    if pkg == folder and len(subs) > 1:
        warnings.append("I counted everything in %s (%s). If the hand-off is one of these folders, give me that one, "
                        "or name it <brand>-handoff as `plan` does." % (folder.name, ", ".join(d.name for d in subs)))
    roles = {}
    for rel in files:
        d = rel.rsplit("/", 1)[0] if "/" in rel else ""
        roles.setdefault(role_of(d), {}).setdefault(d or ".", []).append(rel)
    plan_roles = {}
    for rel in plan_files(size):
        d = rel.rsplit("/", 1)[0] if "/" in rel else ""
        plan_roles[role_of(d)] = plan_roles.get(role_of(d), 0) + 1

    # How many files, in total and for each person.
    if len(files) > TOTAL[size]:
        over.append("The package has %d files. A %s needs about %d (at most %d). Remove the extra colours, "
                    "sizes and file types, and give each person only what they use."
                    % (len(files), size, len(plan_files(size)), TOTAL[size]))
    for role, folders in sorted(roles.items()):
        count = sum(len(v) for v in folders.values())
        if count > ROLE_MAX[size][role]:
            fullest = sorted(folders.items(), key=lambda kv: -len(kv[1]))[:4]
            where = ", ".join("%s (%d)" % (k, len(v)) for k, v in fullest)
            again = " Most of these are the same logo again and again in other colours, sizes and file types." \
                if role == "owner" else ""
            over.append("Too many files for %s: %d, in %s. A %s needs about %d.%s %s"
                        % (WHO[role], count, where, size, plan_roles.get(role, 0), again, KEEP[role]))

    # The same mark in too many file types, even when the folder is not full.
    for role in ("owner", "sign", "printer"):
        for where, rels in sorted(roles.get(role, {}).items()):
            groups = {}
            for rel in rels:
                groups.setdefault(stem_of(rel.rsplit("/", 1)[-1]), []).append(rel.rsplit(".", 1)[-1].lower())
            many = [(s, k) for s, k in sorted(groups.items()) if len(k) > SAME_MARK_MAX[size]]
            if many:
                stem, kinds = many[0]
                over.append("%s: %d of the logos are saved %d to %d times each (for example %s: %s). That is the same "
                            "logo again in other sizes and file types. A %s needs %d at most: keep the SVG and one PNG."
                            % (where, len(many), min(len(k) for _, k in many), max(len(k) for _, k in many), stem,
                               ", ".join(sorted(kinds)), size, SAME_MARK_MAX[size]))

    # The files each person needs.
    names = [(rel, rel.rsplit("/", 1)[-1].lower(), rel.rsplit(".", 1)[-1].lower() if "." in rel else "") for rel in files]
    vector = ("svg", "pdf", "ai", "eps", "dxf")
    if not any(ext in vector for rel, _, ext in names if file_role(rel) == "sign"):
        errors.append("Nothing for the sign maker. Add a folder 02-for-the-sign-maker/ with the logo as vector "
                      "(SVG, or PDF with the text outlined) in the print colours, a one-colour version and a plain note.")
    if not any(ext in vector for rel, _, ext in names if file_role(rel) == "printer"):
        errors.append("Nothing for the printer. Add a folder 03-for-the-printer/ with the bag file as PDF, the "
                      "one-colour stamp at true size and a plain note.")
    if not any(("avatar" in low or "profile" in low) and ext in ("png", "jpg", "jpeg") for _, low, ext in names):
        errors.append("No avatar for Instagram or WhatsApp. Add a square PNG, 1080 px, named like rojhelat-avatar-1080.png.")
    if not any(re.match(r"(readme|notes)\b", low) and rel.count("/") <= 1 for rel, low, _ in names):
        errors.append("No README. Add a README.txt at the top that says which folder is for whom and gives the colour values.")
    for role, who in (("sign", "sign maker"), ("printer", "printer")):
        have = [rel for rel, _, ext in names if ext in ("txt", "md") and file_role(rel) == role]
        if roles.get(role) and not have:
            warnings.append("No plain note for the %s. Add READ-ME-%s.txt: sizes, colours, what to cut or print." % (who, who.replace(" ", "-")))
    if not any("stamp" in low for _, low, _ in names):
        warnings.append("No stamp file. If the client has a rubber stamp, add a one-colour positive at true size; "
                        "if not, ignore this.")

    # Real vectors, and fonts inside PDFs.
    for rel, low, ext in names:
        if ext == "svg":
            s = re.sub(r"<!--.*?-->", "", (pkg / rel).read_text(encoding="utf-8", errors="ignore"), flags=re.S)
            if re.search(r"<(text|tspan|textPath)[\s>]", s):
                errors.append("%s has live text. Outline the text (convert it to paths): a sign maker or printer "
                              "without the font would see a different logo." % rel)
            for tag in re.findall(r"<image\b[^>]*>", s):
                if not re.search(r"""href\s*=\s*["']data:image/svg""", tag):
                    warnings.append("%s holds a bitmap picture inside the SVG, so it is not a true vector. "
                                    "Redraw it as shapes." % rel)
                    break
    guide_pages = None
    for rel, low, ext in names:
        if ext != "pdf":
            continue
        facts = pdf_facts(pkg / rel)
        is_guide = file_role(rel) == "guide" or "guide" in low
        if facts["fonts"] and not facts["embedded"]:
            errors.append("%s uses a font that is not inside the file. Outline the text, or embed the font; "
                          "other computers would swap it for another one." % rel)
        elif facts["fonts"] and not is_guide:
            warnings.append("%s still has text in it (the font is embedded). For artwork, outline the text." % rel)
        if is_guide:
            guide_pages = max(guide_pages or 0, facts["pages"])
    lo, hi = GUIDE_PAGES[size]
    has_guide = any(ext == "pdf" and (file_role(rel) == "guide" or "guide" in low)
                    for rel, low, ext in names)
    if not has_guide:
        msg = "No guide PDF. Add a short guide in 05-guide/ (%d to %d pages for a %s): clear space, minimum sizes, colours, misuse." % (lo, hi, size)
        (warnings if size == "shop" else errors).append(msg)
    elif guide_pages is not None:
        if guide_pages > hi:
            over.append("The guide has %s; a %s needs %d to %d. Cut it to what the people who use the logo need."
                        % (plural(guide_pages, "page"), size, lo, hi))
        elif guide_pages < lo:
            warnings.append("The guide has %s; a %s usually needs %d to %d to hold clear space, sizes, colours and misuse."
                            % (plural(guide_pages, "page"), size, lo, hi))

    # The review (workflow step 7) and what could not be checked.
    design = next((p for p in (pkg / "DESIGN.md", pkg.parent / "DESIGN.md", folder / "DESIGN.md",
                               folder.parent / "DESIGN.md") if p.is_file()), None)
    verdict = None
    if design is None:
        errors.append(STEP7 + ": there is no DESIGN.md next to the package. Make one from assets/DESIGN-template.md "
                      "and fill in its Review and Could not check sections.")
    else:
        verdict, problems = read_review(design.read_text(encoding="utf-8", errors="ignore"))
        errors.extend(problems)

    ok = not errors and (not over or bool(allow_over))
    return {"ok": ok, "size": size, "folder": str(pkg), "files": len(files), "budget": TOTAL[size],
            "errors": errors, "over": over, "warnings": warnings, "guide_pages": guide_pages,
            "review": verdict, "allowed_over": allow_over if over and allow_over else None}


def cmd_check(a):
    folder = pathlib.Path(a.folder)
    if not folder.is_dir():
        print("I can't find the folder %s. Give me the project folder, the one with the logo files." % folder, file=sys.stderr)
        return 2
    rep = check(folder, a.size, a.allow_over)
    if a.json:
        print(json.dumps(rep, indent=1, ensure_ascii=False))
        return 0 if rep["ok"] else 1
    print("Checking %s as a %s hand-off: %d files (budget %d)." % (rep["folder"], a.size, rep["files"], rep["budget"]))
    for title, items in (("Fix these", rep["errors"]),
                         ("Over budget" + (" (allowed)" if a.allow_over else ""), rep["over"]),
                         ("Look at these", rep["warnings"])):
        if items:
            print("\n%s:" % title)
            for x in items:
                print("- " + x)
    if rep["over"] and a.allow_over:
        print('\nOver budget on purpose: "%s". Write this reason in DESIGN.md (Decisions) so it is not lost.' % a.allow_over)
    if rep["review"]:
        print("\nReview: " + rep["review"])
    print("\nPage and font checks read the PDF text only, so they are approximate.")
    if rep["ok"]:
        print("PASSED.")
        return 0
    print("FAILED. Fix the items above" + (", or add --allow-over \"reason\" if the client asked for more." if
                                          rep["over"] and not rep["errors"] else "."))
    return 1


def cmd_review(a):
    path = pathlib.Path(a.path)
    design = path / "DESIGN.md" if path.is_dir() else path
    if not design.is_file():
        print("I can't find %s. Give me the project's DESIGN.md, or the folder it is in." % design, file=sys.stderr)
        return 2
    verdict, problems = read_review(design.read_text(encoding="utf-8", errors="replace"))
    if verdict:
        print("Review: " + verdict)
    if problems:
        print("FAILED. Fix these in %s before the hand-off:" % design)
        for x in problems:
            print("- " + x)
        return 1
    print("PASSED: %s holds the review and a Could not check list." % design)
    return 0


# ---------------------------------------------------------------- pdf: what the file really is

CONTENT_SKIP = re.compile(rb"/Subtype\s*/(?:Image|Type1C|CIDFontType0C|OpenType)|/Length[123]\b|/Type\s*/(?:ObjStm|XRef|Metadata)"
                          rb"|/N\s+[134]\b|/CIDToGIDMap|/FunctionType")
SHOP_QUESTIONS = [
    "Which PDF do they want: PDF/X-1a, PDF/X-4, or any PDF that opens and prints?",
    "Which colour profile do they print to: FOGRA39, FOGRA51 or FOGRA52, or none?",
    "What is their total ink limit (often 300%)?",
    "Do they take RGB files, or must the file be CMYK?",
]


def pdf_text(b):
    """(everything searchable as text, the page-content streams). Chrome keeps its page, font and catalogue
    dictionaries inside compressed object streams, so every FlateDecode stream is decompressed before searching."""
    texts, content = [b.decode("latin-1")], []
    for m in re.finditer(rb"stream\r?\n", b):
        end = b.find(b"endstream", m.end())
        if end < 0:
            continue
        try:
            data = zlib.decompressobj().decompress(b[m.end():end])
        except zlib.error:
            continue
        head = b[max(0, b.rfind(b" obj", 0, m.start())):m.start()]
        t = data.decode("latin-1")
        texts.append(t)
        if not CONTENT_SKIP.search(head):
            content.append(t)
        elif re.search(rb"/Subtype\s*/Image", head):
            texts.append(head.decode("latin-1"))
    return "\n".join(texts), "\n".join(content)


def mm_text(w_pt, h_pt):
    return "%.1f x %.1f mm" % (w_pt * 25.4 / 72, h_pt * 25.4 / 72)


def pdf_report(path, bleed=None):
    b = pathlib.Path(path).read_bytes()
    if not b.startswith(b"%PDF-"):
        raise ValueError("%s is not a PDF file." % pathlib.Path(path).name)
    text, content = pdf_text(b)
    pages = len(re.findall(r"/Type\s*/Page(?![A-Za-z])", text))
    if not pages:
        counts = [int(x) for x in re.findall(r"/Count\s+(\d+)", text)]
        pages = max(counts) if counts else 0
    sizes = []
    for m in re.finditer(r"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", text):
        x0, y0, x1, y1 = (float(v) for v in m.groups())
        sizes.append(mm_text(abs(x1 - x0), abs(y1 - y0)))
    page_mm = sorted(set(sizes), key=sizes.index)
    trims = len(re.findall(r"/TrimBox\s*\[", text))
    bleeds = len(re.findall(r"/BleedBox\s*\[", text))
    intent = re.search(r"/OutputIntents\s*\[\s*(?:<<|\d)", text) is not None
    pdfx = bool(re.search(r"/GTS_PDFXVersion\b|/S\s*/GTS_PDFX\b|pdfx:GTS_PDFXVersion", text))
    rgb_ops = len(re.findall(r"(?<![\w.])-?[\d.]+\s+-?[\d.]+\s+-?[\d.]+\s+(?:rg|RG)\b", content))
    cmyk_ops = len(re.findall(r"(?<![\w.])(?:-?[\d.]+\s+){4}[kK]\b", content))
    images = {"rgb": 0, "cmyk": 0}
    for m in re.finditer(r"/Subtype\s*/Image[^>]*?/ColorSpace\s*/Device(RGB|CMYK)", text):
        images[m.group(1).lower()] += 1
    rgb, cmyk = rgb_ops + images["rgb"], cmyk_ops + images["cmyk"]
    if not rgb and not cmyk:
        rgb, cmyk = ("/DeviceRGB" in text), ("/DeviceCMYK" in text)
    colour = "mixed" if rgb and cmyk else "RGB" if rgb else "CMYK" if cmyk else "grey or none"
    n_fonts = len(re.findall(r"<<[^<>]*/Type\s*/Font(?![A-Za-z])[^<>]*/Subtype\s*/(?:TrueType|Type1|CIDFontType[02]|MMType1)\b[^<>]*>>"
                             r"|<<[^<>]*/Subtype\s*/(?:TrueType|Type1|CIDFontType[02]|MMType1)\b[^<>]*/Type\s*/Font(?![A-Za-z])[^<>]*>>", text))
    n_embedded = len(re.findall(r"<<[^<>]*/Type\s*/FontDescriptor[^<>]*/FontFile\d?(?![A-Za-z])[^<>]*>>", text))
    type3 = len(re.findall(r"/Subtype\s*/Type3\b", text))
    if not n_fonts:                                  # dictionaries with other key order: fall back to the descriptors
        n_fonts = len(re.findall(r"/Type\s*/FontDescriptor(?![A-Za-z])", text))
    fonts_ok = n_embedded >= n_fonts
    chrome = bool(re.search(r"/Producer\s*\(\s*(?:Skia/PDF|Chromium|Google Chrome)", text))
    notx = "" if pdfx and intent else "not PDF/X"
    if pdfx and intent:
        summary = "%s PDF/X file with an output intent: the colours are made for one print condition." % colour
    elif intent:
        summary = "%s PDF with an output intent, but not marked PDF/X: ask the shop if it is enough." % colour
    elif colour == "RGB":
        summary = "RGB PDF%s, not PDF/X (no output intent): the shop converts the colours." % (" from Chrome" if chrome else "")
    elif colour == "CMYK":
        summary = ("CMYK PDF%s, not PDF/X (no output intent): the colours are plain device CMYK; "
                   "the shop's profile decides how they print." % (" from Chrome" if chrome else ""))
    elif colour == "mixed":
        summary = ("PDF%s with RGB and CMYK colour mixed, not PDF/X (no output intent): the shop converts "
                   "the RGB parts." % (" from Chrome" if chrome else ""))
    else:
        summary = "PDF%s with grey or no colour, not PDF/X (no output intent)." % (" from Chrome" if chrome else "")
    trim_if_bleed = None
    if bleed and sizes and not trims:
        m = re.match(r"([\d.]+) x ([\d.]+) mm", page_mm[0])
        trim_if_bleed = "%.1f x %.1f mm" % (float(m.group(1)) - 2 * bleed, float(m.group(2)) - 2 * bleed)
    return {"file": pathlib.Path(path).name, "summary": summary, "pages": pages, "page_mm": page_mm,
            "trimbox": bool(trims) and trims >= max(pages, 1), "bleedbox": bool(bleeds) and bleeds >= max(pages, 1),
            "output_intent": intent, "pdfx": bool(pdfx and intent), "colour": colour, "image_rgb": images["rgb"],
            "fonts": n_fonts, "fonts_embedded": bool(n_fonts) and fonts_ok, "type3_fonts": type3, "from_chrome": chrome,
            "trim_if_bleed": trim_if_bleed, "questions": SHOP_QUESTIONS}


def cmd_pdf(a):
    p = pathlib.Path(a.file)
    if not p.is_file():
        print("I can't find %s. Check the path." % p, file=sys.stderr)
        return 2
    try:
        bleed = float(a.bleed) if a.bleed is not None else None
        if bleed is not None and bleed <= 0:
            raise ValueError("--bleed is the bleed in millimetres, more than 0 (usually 3).")
        r = pdf_report(p, bleed)
    except ValueError as e:
        print(str(e) if "PDF" in str(e) or "bleed" in str(e) else "--bleed must be a number of millimetres, like 3.", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return 0
    yn = lambda v: "yes" if v else "no"
    print(r["file"])
    print("What it is: " + r["summary"])
    print("Pages: %d, size %s" % (r["pages"], ", ".join(r["page_mm"]) or "unknown"))
    print("TrimBox: %s%s" % (yn(r["trimbox"]), "" if r["trimbox"] else "  (the file does not say where to cut: tell the shop the trim size%s)"
                             % (", %s if the page has %g mm of bleed" % (r["trim_if_bleed"], bleed) if r["trim_if_bleed"] else "")))
    print("BleedBox: %s" % yn(r["bleedbox"]))
    print("Output intent (PDF/X): %s" % yn(r["output_intent"]))
    print("Colour: %s%s" % (r["colour"], " (%d picture%s still RGB)" % (r["image_rgb"], "" if r["image_rgb"] == 1 else "s")
                            if r["image_rgb"] and r["colour"] == "mixed" else ""))
    if r["fonts"]:
        print("Fonts: %d, %s" % (r["fonts"], "all embedded" if r["fonts_embedded"]
                                 else "NOT all embedded: outline the text or embed the fonts, or other computers swap them"))
    else:
        print("Fonts: none found (text outlined, or no text)")
    if r["type3_fonts"]:
        print("Type 3 fonts: %d. Chrome writes these for a variable font file; use static font files (print.md section 4)."
              % r["type3_fonts"])
    print("Ask the print shop:")
    for q in r["questions"]:
        print("- " + q)
    print("This reads the file's text, so it is approximate; the shop's own file check decides.")
    return 0


# ---------------------------------------------------------------- ppi: pixels for the printed size

# HP's large-format guide gives 300 ppi for close viewing, 100 to 150 for posters seen from 1.5 to 3 m and
# 50 to 100 for banners from 6 m (a shop guide, secondary). The steps at 1 m (150) and at 3 to 6 m (75) lie
# between those ranges: no source gives them.
def ppi_target(distance):
    """(ppi to aim for, how to say it, a note on where the number comes from)"""
    if distance <= 0.5:
        return 300, "300", "300 ppi is the figure for things held in the hand or read close up."
    if distance <= 1.0:
        return 150, "150", "About 150 ppi at a metre: a middle value between the close-up and poster figures (no source gives it)."
    if distance <= 3.0:
        return 100, "100 to 150", "100 to 150 ppi is the figure for posters seen from 1.5 to 3 m."
    if distance < 6.0:
        return 75, "75", "About 75 ppi from 3 to 6 m: a middle value between the poster and banner figures (no source gives it)."
    return 50, "50 to 100", "50 to 100 ppi is the figure for banners seen from 6 m or more."


def pair(text, what):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)\s*", text or "")
    if not m or float(m.group(1)) <= 0 or float(m.group(2)) <= 0:
        raise ValueError("%s must be two numbers like %s (you wrote '%s')." % (what, "4000x3000" if "pixel" in what else "841x594", text))
    return float(m.group(1)), float(m.group(2))


def ppi_report(px, mm, distance):
    ppi = min(px[0] / (mm[0] / 25.4), px[1] / (mm[1] / 25.4))
    need, label, note = ppi_target(distance)
    verdict = "ok" if ppi >= 0.95 * need else "soft" if ppi >= 0.7 * need else "low"
    return {"ppi": round(ppi, 1), "need_ppi": need, "need_text": label, "note": note, "verdict": verdict, "distance_m": distance,
            "px_needed": [int(round(mm[0] / 25.4 * need)), int(round(mm[1] / 25.4 * need))],
            "max_mm_at_need": [round(px[0] / need * 25.4, 1), round(px[1] / need * 25.4, 1)]}


def cmd_ppi(a):
    try:
        if a.distance is None:
            raise ValueError("Tell me how far away the print is seen from, in metres: --distance 0.4 for a card in the hand, "
                             "1 for a menu on a table, 2 for a poster, 6 for a banner.")
        distance = float(a.distance)
        if distance <= 0:
            raise ValueError("--distance is in metres and more than 0 (for example 2).")
        r = ppi_report(pair(a.px, "--px (the picture's width x height in pixels)"), pair(a.mm, "--mm (the printed width x height in millimetres)"), distance)
    except ValueError as e:
        print(str(e) if len(str(e)) > 30 else "--distance must be a number of metres, like 2.", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print("The picture prints at %.0f ppi (the smaller of its two directions)." % r["ppi"])
    print("Seen from %g m, aim for about %s ppi. %s" % (distance, r["need_text"], r["note"]))
    if r["verdict"] == "ok":
        print("That is enough. Place it at this size.")
    elif r["verdict"] == "soft":
        print("A little soft: fine for a quick look, check it on the proof. For a sharp print it needs about %d x %d pixels at this size."
              % tuple(r["px_needed"]))
    else:
        print("Too low: it will look blurry. At this size it needs about %d x %d pixels. Ask for a bigger picture, print it smaller "
              "(no more than %.0f x %.0f mm at %d ppi), or accept a soft print." % (r["px_needed"][0], r["px_needed"][1],
                                                                                  r["max_mm_at_need"][0], r["max_mm_at_need"][1], r["need_ppi"]))
    print("Source for the targets: HP large-format printing guide (a shop guide, not a standard); the thresholds are in print.md section 3.")
    return 0


# ---------------------------------------------------------------- command line

class Args(argparse.ArgumentParser):
    def error(self, message):
        print(message, file=sys.stderr)
        sys.exit(2)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = Args(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    pl = sub.add_parser("plan", help="print the folder tree to build")
    pl.add_argument("--size")
    pl.add_argument("--name", default="brand", help="the client's short name, used in file names")
    pl.add_argument("--json", action="store_true")
    ck = sub.add_parser("check", help="check a delivered package and its DESIGN.md")
    ck.add_argument("folder")
    ck.add_argument("--size")
    ck.add_argument("--allow-over", metavar="REASON", help="the client asked for more: say why")
    ck.add_argument("--json", action="store_true")
    rv = sub.add_parser("review", help="check that DESIGN.md holds the review (any job, not only a logo package)")
    rv.add_argument("path", help="DESIGN.md, or the project folder it is in")
    pf = sub.add_parser("pdf", help="say what a finished PDF really is, and what to ask the print shop")
    pf.add_argument("file")
    pf.add_argument("--bleed", metavar="MM", help="the bleed the page has, to say what the trim would be")
    pf.add_argument("--json", action="store_true")
    pp = sub.add_parser("ppi", help="does a picture have enough pixels for its printed size and viewing distance")
    pp.add_argument("--px", help="the picture's width x height in pixels, like 4000x3000")
    pp.add_argument("--mm", help="the printed width x height in millimetres, like 841x594")
    pp.add_argument("--distance", help="how far away it is seen from, in metres")
    pp.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.error("Use `plan --size shop` to see what to build, `check <folder> --size shop` to check it, "
                 "`review DESIGN.md` for any other job, `pdf file.pdf` to say what a PDF is, "
                 "or `ppi` to check a picture's pixels.")
    if a.cmd == "review":
        return cmd_review(a)
    if a.cmd == "pdf":
        return cmd_pdf(a)
    if a.cmd == "ppi":
        return cmd_ppi(a)
    if a.size not in SIZES:
        ap.error(ASK)
    return cmd_plan(a) if a.cmd == "plan" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())

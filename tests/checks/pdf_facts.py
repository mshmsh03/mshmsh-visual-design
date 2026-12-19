"""Task 1: say what a PDF really is, and write its trim and bleed boxes.

`cmyk.py pdf --bleed MM` writes TrimBox and BleedBox on every page. `handoff.py pdf FILE` reads a finished
PDF (also one that keeps its objects in compressed object streams, as Chrome's do) and says in one plain
line what it is, then lists the questions for the print shop."""
import json, re, zlib


def classic_pdf(pages):
    """pages: list of (extra page entries, content bytes). Page 2 and later inherit the MediaBox of the Pages node."""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>"}
    kids, n = [], 3
    for i, (extra, content) in enumerate(pages):
        page, cont = n, n + 1
        kids.append(b"%d 0 R" % page)
        media = b"/MediaBox [0 0 283.46 170.08] " if i == 0 else b""
        objs[page] = b"<< /Type /Page /Parent 2 0 R " + media + extra + b" /Contents %d 0 R /Resources << >> >>" % cont
        data = zlib.compress(content)
        objs[cont] = b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(data) + data + b"\nendstream"
        n += 2
    objs[2] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d /MediaBox [0 0 283.46 170.08] >>" % len(pages)
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = {}
    for k in sorted(objs):
        offs[k] = len(out)
        out += b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n"
    size = max(objs) + 1
    xr = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for k in range(1, size):
        out += (b"%010d 00000 n \n" % offs[k]) if k in offs else b"0000000000 65535 f \n"
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xr)
    return bytes(out)


def objstm_pdf(media="[0 0 595.276 841.89]", boxes="", content=b"0.1 0.2 0.3 rg 0 0 10 10 re f",
               font="embedded", intent=False, producer="Skia/PDF m120", pages=1):
    """A PDF like Chrome writes it: the page, font and catalogue dictionaries live in one compressed
    object stream, so none of them can be found by searching the file's own bytes."""
    inner = [
        "<< /Type /Catalog /Pages 2 0 R" + (
            " /OutputIntents [ << /Type /OutputIntent /S /GTS_PDFX /OutputConditionIdentifier (FOGRA39) >> ]"
            if intent else "") + " >>",
        "<< /Type /Pages /Kids [" + " ".join("%d 0 R" % (10 + i) for i in range(pages)) + "] /Count %d >>" % pages,
        "<< /Producer (%s) %s >>" % (producer, "/GTS_PDFXVersion (PDF/X-4)" if intent else ""),
    ]
    nums = [1, 2, 3]
    if font:
        inner.append("<< /Type /Font /Subtype /TrueType /BaseFont /ABCDEF+Beiruti /FontDescriptor 5 0 R >>")
        inner.append("<< /Type /FontDescriptor /FontName /ABCDEF+Beiruti"
                     + (" /FontFile2 6 0 R" if font == "embedded" else "") + " >>")
        nums += [4, 5]
    for i in range(pages):
        inner.append("<< /Type /Page /Parent 2 0 R /MediaBox %s %s /Contents 8 0 R /Resources << >> >>" % (media, boxes))
        nums.append(10 + i)
    head, body = "", ""
    for num, text in zip(nums, inner):
        head += "%d %d " % (num, len(body))
        body += text + "\n"
    objstm = zlib.compress((head + "\n" + body).encode("latin-1"))
    cont = zlib.compress(content)
    out = bytearray(b"%PDF-1.7\n%\xb5\xed\xae\xfb\n")
    out += b"8 0 obj\n<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(cont) + cont + b"\nendstream\nendobj\n"
    out += (b"9 0 obj\n<< /Type /ObjStm /N %d /First %d /Length %d /Filter /FlateDecode >>\nstream\n"
            % (len(nums), len(head) + 1, len(objstm))) + objstm + b"\nendstream\nendobj\n"
    if font == "embedded":
        out += b"6 0 obj\n<< /Length 4 >>\nstream\nabcd\nendstream\nendobj\n"
    xs = zlib.compress(b"\x00" * 16)
    out += b"20 0 obj\n<< /Type /XRef /Size 21 /W [1 2 1] /Root 1 0 R /Length %d /Filter /FlateDecode >>\nstream\n" % len(xs)
    out += xs + b"\nendstream\nendobj\nstartxref\n0\n%%EOF\n"
    return bytes(out)



def run(ctx):
    cmyk, hp = ctx.sd / "scripts" / "cmyk.py", ctx.sd / "scripts" / "handoff.py"
    w = ctx.out / "pdf_facts"
    w.mkdir(parents=True, exist_ok=True)

    # ---- cmyk.py pdf --bleed -----------------------------------------------------------------------
    old_trim = b"/TrimBox [1 1 2 2]"                                 # a wrong one that must be replaced
    src = w / "two.pdf"
    src.write_bytes(classic_pdf([(old_trim, b"0.85 0.63 0.18 rg 0 0 50 50 re f"), (b"", b"0 0 0 rg 5 5 9 9 re f")]))
    dst = w / "two-bleed.pdf"
    r = ctx.py(cmyk, "pdf", src, dst, "--bleed", "3")
    d = dst.read_bytes() if dst.exists() else b""
    ctx.step("pdf --bleed 3 converts and exits 0", r.returncode == 0 and bool(d), r.stdout + r.stderr)
    text = d.decode("latin-1")
    trims = re.findall(r"/TrimBox\s*\[([^\]]*)\]", text)
    bleeds = re.findall(r"/BleedBox\s*\[([^\]]*)\]", text)
    ctx.step("pdf --bleed: every page has one TrimBox and one BleedBox (2 pages, the old TrimBox replaced)",
             len(trims) == 2 and len(bleeds) == 2 and "1 1 2 2" not in text, "%s / %s" % (trims, bleeds))
    want = [3 * 72 / 25.4, 3 * 72 / 25.4, 283.46 - 3 * 72 / 25.4, 170.08 - 3 * 72 / 25.4]
    ok = bool(trims) and all(len(t.split()) == 4 and all(abs(float(a) - b) < 0.01 for a, b in zip(t.split(), want))
                             for t in trims)
    ctx.step("pdf --bleed 3: TrimBox is the page less 3 mm on each side (8.504 8.504 274.956 161.576), also on the page that inherits its size",
             ok, trims)
    ctx.step("pdf --bleed: BleedBox is the whole page (the artwork runs to the page edge)",
             bool(bleeds) and all(all(abs(float(a) - b) < 0.01 for a, b in zip(t.split(), (0, 0, 283.46, 170.08))) for t in bleeds), bleeds)
    r2 = ctx.py(cmyk, "check", dst)
    ctx.step("the file with boxes still opens, and `check` reads the trim as 94.0 x 54.0 mm",
             r2.returncode == 0 and "TrimBox 94.0 x 54.0 mm" in r2.stdout and "BleedBox 100.0 x 60.0 mm" in r2.stdout,
             r2.stdout + r2.stderr)
    nob = w / "two-nobleed.pdf"
    ctx.py(cmyk, "pdf", src, nob)
    ctx.step("pdf without --bleed leaves the boxes alone (it adds no BleedBox)", b"BleedBox" not in nob.read_bytes())
    for bad, why in (("0", "zero"), ("-2", "negative"), ("60", "more than half the page"), ("abc", "not a number")):
        o = w / ("bad-%s.pdf" % why.split()[0])
        r = ctx.py(cmyk, "pdf", src, o, "--bleed", bad)
        ctx.step("pdf --bleed %s (%s) exits 2 with a plain message and writes nothing" % (bad, why),
                 r.returncode == 2 and r.stderr.strip() != "" and not o.exists(), r.stdout + r.stderr)

    # ---- handoff.py pdf: what the file really is -----------------------------------------------------
    def say(path, *extra):
        r = ctx.py(hp, "pdf", path, *extra)
        return r, (r.stdout + r.stderr)

    chrome = w / "chrome.pdf"
    chrome.write_bytes(objstm_pdf())
    r, o = say(chrome)
    low = o.lower()
    ctx.step("pdf: a Chrome-style RGB PDF is called 'RGB PDF from Chrome, not PDF/X' in one plain line",
             r.returncode == 0 and re.search(r"rgb pdf from chrome, not pdf/x", low) and "shop converts the colours" in low, o)
    ctx.step("pdf: reads objects inside compressed object streams (colour RGB, fonts embedded, page 210.0 x 297.0 mm)",
             "210.0 x 297.0 mm" in o and re.search(r"colou?r:\s*rgb", low) and re.search(r"fonts?:.*embedded", low), o)
    ctx.step("pdf: says there is no TrimBox, no BleedBox and no output intent",
             re.search(r"trimbox:\s*no", low) and re.search(r"bleedbox:\s*no", low) and re.search(r"output intent[^\n]*:\s*no", low), o)
    ctx.step("pdf: lists the four questions for the print shop (which PDF, which profile, the ink limit, whether RGB is taken)",
             all(k in o for k in ("PDF/X-1a", "PDF/X-4", "FOGRA39", "FOGRA51", "FOGRA52")) and "ink limit" in low
             and re.search(r"take rgb|accept rgb|rgb files", low), o)
    boxed = w / "chrome-boxes.pdf"
    boxed.write_bytes(objstm_pdf(media="[0 0 258.425 175.748]",
                                 boxes="/TrimBox [8.504 8.504 249.921 167.244] /BleedBox [0 0 258.425 175.748]"))
    r, o = say(boxed)
    ctx.step("pdf: TrimBox and BleedBox written inside an object stream are found, and the page is 91.2 x 62.0 mm",
             re.search(r"trimbox:\s*yes", o.lower()) and re.search(r"bleedbox:\s*yes", o.lower()) and "91.2 x 62.0 mm" in o, o)
    cm = w / "cmyk.pdf"
    cm.write_bytes(objstm_pdf(content=b"0 0.8 0.95 0 k 0 0 10 10 re f 0 0 0 1 K"))
    r, o = say(cm)
    ctx.step("pdf: CMYK colour is reported as CMYK, and still 'not PDF/X' without an output intent",
             re.search(r"colou?r:\s*cmyk", o.lower()) and "not pdf/x" in o.lower() and "rgb pdf" not in o.lower(), o)
    px = w / "pdfx.pdf"
    px.write_bytes(objstm_pdf(content=b"0 0 0 1 k 0 0 10 10 re f", intent=True, boxes="/TrimBox [1 1 2 2] /BleedBox [0 0 3 3]"))
    r, o = say(px)
    ctx.step("pdf: a PDF/X file with an output intent is called PDF/X (and not 'not PDF/X')",
             re.search(r"output intent[^\n]*:\s*yes", o.lower()) and "pdf/x" in o.lower() and "not pdf/x" not in o.lower(), o)
    un = w / "unembedded.pdf"
    un.write_bytes(objstm_pdf(font="unembedded"))
    r, o = say(un)
    ctx.step("pdf: a font that is not inside the file is named as a problem",
             re.search(r"not (all )?embedded", o, re.I) is not None, o)
    mix = w / "mixed.pdf"
    mix.write_bytes(objstm_pdf(content=b"0.1 0.2 0.3 rg 0 0 5 5 re f 0 0 0 1 k 6 6 5 5 re f"))
    r, o = say(mix)
    ctx.step("pdf: RGB and CMYK in the same page content is called mixed", "mixed" in o.lower(), o)
    r, o = say(boxed, "--json")
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = {}
    ctx.step("pdf --json parses: pages, page_mm, trimbox, bleedbox, output_intent, pdfx, colour, fonts_embedded, summary",
             r.returncode == 0 and all(k in data for k in ("pages", "page_mm", "trimbox", "bleedbox", "output_intent", "pdfx",
                                                             "colour", "fonts_embedded", "summary"))
             and data.get("trimbox") is True and data.get("pdfx") is False, o)
    junk = w / "junk.pdf"
    junk.write_bytes(b"This is a text file, not a PDF.\n")
    r, o = say(junk)
    ctx.step("pdf: a file that is not a PDF exits 2 and says so", r.returncode == 2 and "not a pdf" in o.lower(), o)
    r, o = say(w / "missing.pdf")
    ctx.step("pdf: a missing file exits 2 with a plain message", r.returncode == 2 and o.strip() != "", o)
    r, o = say(chrome, "--bleed", "3")
    ctx.step("pdf --bleed 3 on a file with no TrimBox says what the trim would be (204.0 x 291.0 mm for an A4 page that has 3 mm bleed)",
             r.returncode == 0 and "204.0 x 291.0" in o, o)

    # ---- a real Chrome PDF, end to end -----------------------------------------------------------------
    if not ctx.can_render:
        ctx.skip("pdf facts on a real Chrome PDF", "needs Node 22+ and Chrome or Chromium")
        return
    import shutil, subprocess
    fx = ctx.root / "tests" / "fixtures" / "print-colour.html"
    shutil.copy(fx, w / "print-colour.html")
    pr = subprocess.run([ctx.node, str(ctx.sd / "scripts" / "shoot.mjs"), "print-colour.html", "real", "--pdf", "--name=real"],
                        cwd=w, capture_output=True, text=True, timeout=180)
    real = w / "real" / "real.pdf"
    ctx.step("shoot.mjs --pdf makes a real Chrome PDF to read", pr.returncode == 0 and real.exists(), pr.stdout + pr.stderr)
    if not real.exists():
        return
    r, o = say(real)
    ctx.step("a real Chrome PDF is called an RGB PDF from Chrome, not PDF/X, with no TrimBox",
             r.returncode == 0 and "rgb pdf from chrome, not pdf/x" in o.lower() and re.search(r"trimbox:\s*no", o.lower()), o)
    out = w / "real" / "real-bleed.pdf"
    r = ctx.py(cmyk, "pdf", real, out, "--bleed", "3")
    ctx.step("cmyk.py pdf --bleed 3 works on the real Chrome PDF", r.returncode == 0 and out.exists(), r.stdout + r.stderr)
    if out.exists():
        r, o = say(out)
        ctx.step("after pdf --bleed the real file has TrimBox and BleedBox, is CMYK, and is still not PDF/X",
                 re.search(r"trimbox:\s*yes", o.lower()) and re.search(r"bleedbox:\s*yes", o.lower())
                 and re.search(r"colou?r:\s*cmyk", o.lower()) and "not pdf/x" in o.lower(), o)

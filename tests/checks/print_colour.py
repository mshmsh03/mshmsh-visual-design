"""scripts/cmyk.py: print colour. Physical expectations, not circular ones: white prints as no ink,
black as black ink alone, a vivid screen green or blue cannot be printed, a PDF that comes out still opens."""
import json, re, zlib, xml.etree.ElementTree as ET


def build_pdf(objs, trailer_extra=b"", xref_stream=False):
    """objs: {number: bytes of the object body}. Writes a classic cross-reference table."""
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offs = {}
    for n in sorted(objs):
        offs[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n] + b"\nendobj\n"
    size = max(objs) + 1
    xr = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for n in range(1, size):
        out += (b"%010d 00000 n \n" % offs[n]) if n in offs else b"0000000000 65535 f \n"
    out += b"trailer\n<< /Size %d /Root 1 0 R %s >>\nstartxref\n%d\n%%%%EOF\n" % (size, trailer_extra, xr)
    return bytes(out)


def stream(d, data, flate=False):
    if flate:
        data = zlib.compress(data)
        d += b" /Filter /FlateDecode"
    return b"<< %s /Length %d >>\nstream\n" % (d, len(data)) + data + b"\nendstream"


CONTENT = (b"0.851 0.6275 0.1804 rg 0 0 283 170 re f\n"          # ochre #D9A02E
           b"0 0 0 rg 10 10 60 60 re f\n"                         # pure black
           b"1 1 1 rg 20 20 10 10 re f\n"                         # white
           b"/DeviceRGB cs 0.1 0.502 0.902 sc 100 100 20 20 re f\n"
           b"0.902 0.302 0.102 RG 2 w 0 0 m 50 50 l S\n"
           b"q /CsA cs 0.2 0.4 0.6 scn 150 10 20 20 re f Q\n"     # a named colour space that is DeviceRGB
           b"0.898 0.2784 0.1059 rg 200 10 30 30 re f\n"          # #E5471B
           b"/Fm1 Do\n"
           b"q 10 0 0 10 100 100 cm /Im1 Do Q\n"
           b"BT /F1 12 Tf 10 150 Td (not 0.2 0.3 0.4 rg here) Tj ET\n"
           b"BI /W 8 /H 1 /CS /G /BPC 8 ID 1 1 1 rg\nEI\n"             # 8 grey pixels that read like a colour command
           b"0.5 g 5 5 5 5 re f\n")
FORM = b"0.9 0.1 0.1 rg 0 0 20 20 re f\n"


def rgb_pdf():
    return build_pdf({
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 283.46 170.08] /TrimBox [8.5 8.5 274.96 161.58] "
            b"/Contents 4 0 R /Resources << /Font << /F1 7 0 R >> /XObject << /Fm1 5 0 R /Im1 6 0 R >> "
            b"/ColorSpace << /CsA /DeviceRGB >> >> >>"),
        4: stream(b"", CONTENT, flate=True),
        5: stream(b"/Type /XObject /Subtype /Form /BBox [0 0 50 50] /Resources << >>", FORM),
        6: stream(b"/Type /XObject /Subtype /Image /Width 1 /Height 1 /ColorSpace /DeviceRGB /BitsPerComponent 8", b"\x10\x20\x30"),
        7: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    })


def read_streams(d):
    """Every stream of a PDF made by us or by cmyk.py: (number, dict text, decoded bytes, raw length ok)."""
    res = []
    for m in re.finditer(rb"(\d+) 0 obj\s*<<(.*?)>>\s*stream\r?\n", d, re.S):
        dic = m.group(2)
        length = re.search(rb"/Length (\d+)", dic)
        raw = d[m.end():m.end() + int(length.group(1))] if length else b""
        ok = bool(length) and d[m.end() + len(raw):].lstrip(b"\r\n").startswith(b"endstream")
        try:
            data = zlib.decompress(raw) if b"FlateDecode" in dic else raw
        except zlib.error:
            data, ok = raw, False
        res.append((int(m.group(1)), dic, data, ok))
    return res


def structure_problems(d):
    bad = []
    sx = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", d)
    if not sx:
        return ["no startxref at the end"]
    if d[int(sx.group(1)):int(sx.group(1)) + 4] != b"xref":
        bad.append("startxref does not point at 'xref'")
    else:
        sec = d[int(sx.group(1)):]
        m = re.match(rb"xref\s+0 (\d+)\s", sec)
        if not m:
            return bad + ["xref header unreadable"]
        rows = sec[m.end():m.end() + 20 * int(m.group(1))]
        if len(rows) != 20 * int(m.group(1)):
            bad.append("xref rows are not 20 bytes each")
        for i in range(int(m.group(1))):
            row = rows[20 * i:20 * i + 20]
            if row[17:18] == b"n" and not re.match(rb"%d 0 obj" % i, d[int(row[:10]):int(row[:10]) + 20]):
                bad.append(f"xref entry {i} does not point at '{i} 0 obj'")
    for n, dic, data, ok in read_streams(d):
        if not ok:
            bad.append(f"object {n}: /Length or the stream itself is wrong")
    return bad


def text_of(d):
    """Content of every stream that is page or form content (images, fonts and the like are left out)."""
    return b"\n".join(data for n, dic, data, ok in read_streams(d)
                      if b"/Subtype /Image" not in dic and b"Length1" not in dic)


def strip_strings(b):
    return re.sub(rb"ID .*?\nEI", b"ID EI", re.sub(rb"\([^()]*\)", b"()", b), flags=re.S)


def run(ctx):
    cmyk = ctx.sd / "scripts" / "cmyk.py"
    if not cmyk.exists():
        for what in ("scripts/cmyk.py exists", "colours: white, black, greys, red, green, blue, ink limit, settling",
                     "pdf: converts RGB to CMYK and keeps the file valid", "pdf: refuses what it cannot rewrite safely",
                     "check: counts colours, images, fonts and page boxes", "swatches: writes an SVG strip"):
            ctx.step(what, False, "scripts/cmyk.py is not written yet")
        return

    m = ctx.load("cmyk")

    def colours(*hexes, js=True):
        r = ctx.py(cmyk, "colours", *hexes, *(["--json"] if js else []))
        try:
            return r, json.loads(r.stdout)["colours"] if js else None
        except (ValueError, KeyError):
            return r, None

    # --- colours -------------------------------------------------------------------------------------
    r, c = colours("#FFFFFF", "#000000", "#808080", "#333333", "#CCCCCC", "#FF0000", "#00FF00", "#0000FF",
                   "#7A5C45", "#D9A02E", "#1F2A5A")
    ctx.step("colours --json prints JSON with a list of colours and the fields a builder needs",
             r.returncode == 0 and c is not None and len(c) == 11
             and all({"input", "cmyk", "prints_as", "shift", "shift_word", "total_ink", "use_on_screen"} <= set(x) for x in c),
             r.stdout + r.stderr)
    if not c:
        return
    by = {x["input"].upper(): x for x in c}
    ctx.step("white is all zeros: no ink", by["#FFFFFF"]["cmyk"] == [0, 0, 0, 0], by["#FFFFFF"])
    ctx.step("pure black is K only: 0 0 0 100", by["#000000"]["cmyk"] == [0, 0, 0, 100], by["#000000"])
    r = ctx.py(cmyk, "colours", "#000000")
    ctx.step("the text answer for black says 0 0 0 100 and that black text and thin lines are K only",
             r.returncode == 0 and "0 0 0 100" in r.stdout and re.search(r"K only", r.stdout) and "thin" in r.stdout, r.stdout + r.stderr)
    bad = [h for h in ("#808080", "#333333", "#CCCCCC") if not (max(by[h]["cmyk"][:3]) <= 10 and by[h]["cmyk"][3] >= 15)]
    ctx.step("neutral greys are K-heavy (little C, M or Y)", not bad, [by[h]["cmyk"] for h in bad])
    cc, mm, yy, kk = by["#FF0000"]["cmyk"]
    ctx.step("#FF0000 prints with high M and Y and almost no C", mm >= 70 and yy >= 70 and cc <= 10 and kk <= 10, by["#FF0000"]["cmyk"])
    ctx.step("a vivid green and a vivid blue are reported as a big shift",
             by["#00FF00"]["shift_word"] == "big" and by["#0000FF"]["shift_word"] == "big",
             (by["#00FF00"]["shift"], by["#0000FF"]["shift"]))
    ctx.step("a mid grey and a muted brown are close",
             by["#808080"]["shift_word"] == "close" and by["#7A5C45"]["shift_word"] == "close",
             (by["#808080"]["shift"], by["#7A5C45"]["shift"]))
    ctx.step("big shifts name the colour to use on screen too; close ones need none",
             re.fullmatch(r"#[0-9A-F]{6}", by["#00FF00"]["use_on_screen"] or "") and by["#00FF00"]["use_on_screen"] != "#00FF00"
             and by["#808080"]["use_on_screen"] is None, (by["#00FF00"]["use_on_screen"], by["#808080"]["use_on_screen"]))
    ochre = by["#D9A02E"]
    ctx.step("the ochre ground comes out with little C, a strong Y, a middling M, little K, and a shift number",
             0 <= ochre["shift"] <= 40 and ochre["cmyk"][0] <= 25 and ochre["cmyk"][2] >= 60 and 15 <= ochre["cmyk"][1] <= 60
             and ochre["cmyk"][3] <= 20, ochre)
    ctx.step("total ink is reported and is the sum of the four numbers",
             all(x["total_ink"] == sum(x["cmyk"]) for x in c), [(x["input"], x["total_ink"], x["cmyk"]) for x in c])
    r = ctx.py(cmyk, "colours", "#D9A02E", "#00FF00")
    ctx.step("the text answer ends with one line: an estimate for a typical coated-paper press, the printer's proof decides",
             r.returncode == 0 and "estimate" in r.stdout.strip().splitlines()[-1].lower()
             and "coated" in r.stdout.strip().splitlines()[-1].lower() and "proof" in r.stdout.strip().splitlines()[-1].lower(),
             r.stdout + r.stderr)
    r2 = ctx.py(cmyk, "colors", "#D9A02E")
    ctx.step("'colors' works like 'colours'", r2.returncode == 0 and "D9A02E" in r2.stdout.upper(), r2.stdout + r2.stderr)
    r = ctx.py(cmyk, "colours", "#D9A02E", "nonsense")
    ctx.step("a bad colour exits 2 and says what a colour looks like", r.returncode == 2 and "#" in r.stderr and "nonsense" in r.stderr,
             r.stdout + r.stderr)
    r = ctx.py(cmyk, "colours", "D9A02E", "#fa0")
    ctx.step("hex works with or without #, and in 3-digit form", r.returncode == 0 and r.stdout.upper().count("CMYK") >= 2, r.stdout + r.stderr)

    steps = (0, 64, 128, 192, 255)
    grid = ["#%02X%02X%02X" % (a, b, d) for a in steps for b in steps for d in steps]
    r, g = colours(*grid)
    over = [(x["input"], x["cmyk"]) for x in g if sum(x["cmyk"]) > 300] if g else None
    ctx.step(f"total ink never goes over 300% across {len(grid)} colours", g is not None and len(g) == len(grid) and not over, over or r.stderr)
    ints = g is not None and all(all(isinstance(v, int) and 0 <= v <= 100 for v in x["cmyk"]) for x in g)
    ctx.step("every CMYK value is a whole percent from 0 to 100", ints)
    # The model never needs more than 300% on its own (K over CMY adds no darkness), so push the search: start it
    # from all four inks at 100% with a target nothing can reach, and it has to come back to 300% or less.
    got = m._search(((0.0, 0.0, 0.0), 0.0), [1, 1, 1, 1])
    ctx.step("the search itself keeps total ink at 300% or less, even from 400% and for a target darker than any press ink",
             sum(got) <= 3.0 + 1e-9, got)

    pick = ["#D9A02E", "#1F2A5A", "#E5471B", "#2E8B57", "#6A4C93", "#F2C14E", "#7A5C45", "#C0C0C0"]
    r, first = colours(*pick)
    r, second = colours(*[x["prints_as"] for x in first]) if first else (None, None)
    worst = max(x["shift"] for x in second) if second else 99
    ctx.step("converting a 'prints as' colour again settles: it shifts by 3 or less", second is not None and worst <= 3, worst)

    # --- the model against the press data it is built on ---------------------------------------------
    iso = {(1, 0, 0, 0): (56, -35, -53), (0, 1, 0, 0): (48, 75, -5), (0, 0, 1, 0): (89, -4, 92), (0, 0, 0, 1): (16, 0, 0),
           (0, 1, 1, 0): (48, 69, 46), (1, 0, 1, 0): (49, -66, 24), (1, 1, 0, 0): (25, 21, -47)}
    def seen_on_paper(lab):             # the data is measured on the paper; the model works relative to the paper white
        x = m.lab_to_rel_xyz_d50(*lab)
        return m.rel_to_lab(tuple(x[i] / m._PAPER[i] for i in range(3)))
    off = {k: round(m.de2000(m.press_lab(k), seen_on_paper(v)), 2) for k, v in iso.items()}
    ctx.step("the model prints the seven solid colours within 0.5 dE of the ISO 12647-2 data", max(off.values()) <= 0.5, off)
    ctx.step("no ink is the paper: white, with no colour cast",
             abs(m.press_lab((0, 0, 0, 0))[0] - 100) < 0.01 and all(abs(v) < 0.01 for v in m.press_lab((0, 0, 0, 0))[1:]))
    ctx.step("sRGB white is the paper white and sRGB black is no light",
             max(abs(v - 1) for v in m.rgb_to_rel((255, 255, 255))) < 0.002 and max(m.rgb_to_rel((0, 0, 0))) < 1e-9, m.rgb_to_rel((255, 255, 255)))
    ctx.step("CIEDE2000 gives the published test value 2.0425", abs(m.de2000((50, 2.6772, -79.7751), (50, 0, -82.7485)) - 2.0425) < 0.001)
    paper, solid = m.press_rel(0, 0, 0, 0), m.press_rel(1, 0, 0, 0)
    tint = m.press_rel(0.5, 0, 0, 0)
    area = (1 - tint[0] / paper[0]) / (1 - solid[0] / paper[0])        # Murray-Davies on the red channel (cyan's channel), plain reflectance
    ctx.step("a 50% cyan tint prints with the dot gain the press data lists (it looks about 60 to 72% covered)", 0.60 <= area <= 0.72, area)

    # --- pdf and check -------------------------------------------------------------------------------
    src = ctx.out / "rgb.pdf"
    src.write_bytes(rgb_pdf())
    before = src.read_bytes()
    dst = ctx.out / "rgb-cmyk.pdf"
    r = ctx.py(cmyk, "pdf", src, dst, "--map", "#E5471B=0,80,95,0")
    d = dst.read_bytes() if dst.exists() else b""
    ctx.step("pdf converts a hand-made RGB PDF, exits 0 and writes the new file", r.returncode == 0 and bool(d), r.stdout + r.stderr)
    if not d:
        return
    body = strip_strings(text_of(d))
    ctx.step("pdf: no rg or RG is left, and k and K are there",
             not re.search(rb"\b(rg|RG)\b", body) and re.search(rb"\bk\b", body) and re.search(rb"\bK\b", body), body[:600])
    ctx.step("pdf: '/DeviceRGB cs' and the named RGB space '/CsA cs' became /DeviceCMYK cs with four numbers",
             b"/DeviceRGB" not in body and b"/CsA" not in body
             and len(re.findall(rb"/DeviceCMYK cs [\d. ]+ sc\b", body)) == 1 and len(re.findall(rb"/DeviceCMYK cs [\d. ]+ scn\b", body)) == 1
             and all(len(m.split()) == 4 for m in re.findall(rb"/DeviceCMYK cs ([\d. ]+) sc\b", body)), body[:600])
    ctx.step("pdf: black is exactly '0 0 0 1 k' and white '0 0 0 0 k'", b"0 0 0 1 k" in body and b"0 0 0 0 k" in body, body[:400])
    ctx.step("pdf: a --map colour appears verbatim ('0 0.8 0.95 0 k'), and in the report", b"0 0.8 0.95 0 k" in body and "0 80 95 0" in r.stdout,
             r.stdout)
    ctx.step("pdf: the form XObject's colour was converted too (its stream has no rg)",
             any(b"Subtype /Form" in dic and not re.search(rb"\brg\b", data) and re.search(rb"\bk\b", data)
                 for n, dic, data, ok in read_streams(d)))
    ctx.step("pdf: text in a string, and the bytes of an inline image, that look like colour commands are left alone",
             b"(not 0.2 0.3 0.4 rg here)" in text_of(d) and b"ID 1 1 1 rg\nEI" in text_of(d))
    ctx.step("pdf: the output differs from the input, and the input file is untouched", d != before and src.read_bytes() == before)
    ctx.step("pdf: xref offsets point at 'N 0 obj', startxref is right, every /Length is right", not structure_problems(d), structure_problems(d))
    ctx.step("pdf: reports how many colours it converted, as '#hex -> C M Y K'",
             re.search(r"\b8 colours", r.stdout) and "#D9A02E -> " in r.stdout.upper().replace("#d9a02e", "#D9A02E"), r.stdout)
    low = r.stdout.lower()
    ctx.step("pdf: warns plainly that images (and inline images) stay RGB", "image" in low and "stay" in low and "rgb" in low, r.stdout)
    ctx.step("pdf: leaves the image object and the page size alone",
             b"/Subtype /Image" in d and b"/MediaBox [0 0 283.46 170.08]" in d and b"/TrimBox [8.5 8.5 274.96 161.58]" in d)
    r = ctx.py(cmyk, "pdf", src, src)
    ctx.step("pdf never overwrites its input: same file as output exits 2", r.returncode == 2 and src.read_bytes() == before, r.stdout + r.stderr)

    r = ctx.py(cmyk, "check", src, "--json")
    try:
        rep = json.loads(r.stdout)
        rep = rep["files"][0] if isinstance(rep, dict) else rep[0]
    except (ValueError, KeyError, IndexError):
        rep = {}
    ctx.step("check --json: counts RGB colour operators, grey, image colour space, fonts and the page boxes",
             r.returncode == 0 and rep.get("rgb", 0) >= 8 and rep.get("cmyk", 1) == 0 and rep.get("grey", 0) >= 1
             and "DeviceRGB" in json.dumps(rep.get("image_colour_spaces", "")) and rep.get("fonts_embedded") is False
             and "100.0 x 60.0" in json.dumps(rep.get("page_mm", "")) and "TrimBox" in json.dumps(rep.get("boxes", "")),
             r.stdout + r.stderr)
    r = ctx.py(cmyk, "check", src, "--cmyk")
    ctx.step("check --cmyk exits 1 while RGB colour is left", r.returncode == 1 and "RGB" in r.stdout, r.stdout + r.stderr)
    r = ctx.py(cmyk, "check", dst, "--cmyk")
    ctx.step("check --cmyk exits 0 on the converted file", r.returncode == 0 and "CMYK" in r.stdout, r.stdout + r.stderr)
    r = ctx.py(cmyk, "check", src, dst)
    ctx.step("check takes several PDFs at once", r.returncode == 0 and r.stdout.count("rgb.pdf") >= 1 and r.stdout.count("rgb-cmyk.pdf") >= 1,
             r.stdout + r.stderr)

    # --- a PDF it cannot rewrite safely: change nothing, exit 2 ---------------------------------------
    cases = {
        "xrefstream": (b"%PDF-1.5\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [] /Count 0 >>\nendobj\n"
                       b"3 0 obj\n<< /Type /XRef /Size 4 /W [1 2 1] /Root 1 0 R /Length 4 >>\nstream\n\x01\x00\x09\x00\nendstream\nendobj\n"
                       b"startxref\n130\n%%EOF\n"),
        "objstm": build_pdf({1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [] /Count 0 >>",
                             3: stream(b"/Type /ObjStm /N 1 /First 4", b"9 0 << >>")}),
        "encrypted": build_pdf({1: b"<< /Type /Catalog /Pages 2 0 R >>", 2: b"<< /Type /Pages /Kids [] /Count 0 >>"},
                               trailer_extra=b"/Encrypt 3 0 R"),
        "notpdf": b"This is a text file, not a PDF.\n",
    }
    for name, data in cases.items():
        p, o = ctx.out / f"{name}.pdf", ctx.out / f"{name}-out.pdf"
        p.write_bytes(data)
        r = ctx.py(cmyk, "pdf", p, o)
        ctx.step(f"pdf: a PDF it cannot rewrite safely ({name}) exits 2, writes no output and says what to do instead",
                 r.returncode == 2 and not o.exists() and p.read_bytes() == data and re.search(r"Chrome|printer", r.stderr + r.stdout),
                 r.stdout + r.stderr)
    r = ctx.py(cmyk, "pdf", ctx.out / "missing.pdf", ctx.out / "x.pdf")
    ctx.step("pdf: a file that is not there exits 2 with a plain message", r.returncode == 2 and r.stderr.strip() != "", r.stdout + r.stderr)

    # --- a real Chrome PDF -----------------------------------------------------------------------------
    if not ctx.can_render:
        ctx.skip("pdf converts a real Chrome PDF", "needs Node 22+ and Chrome or Chromium")
    else:
        import subprocess
        shoot = ctx.sd / "scripts" / "shoot.mjs"
        fx = ctx.root / "tests" / "fixtures" / "print-colour.html"
        pr = subprocess.run([ctx.node, str(shoot), str(fx), "pc", "--pdf", "--name=chrome"], cwd=ctx.out,
                            capture_output=True, text=True, timeout=180)
        cp = ctx.out / "pc" / "chrome.pdf"
        ctx.step("shoot.mjs --pdf makes the Chrome fixture PDF", pr.returncode == 0 and cp.exists(), pr.stdout + pr.stderr)
        if cp.exists():
            co = ctx.out / "pc" / "chrome-cmyk.pdf"
            r = ctx.py(cmyk, "pdf", cp, co, "--map", "#E5471B=0,80,95,0", "--map", "#1F2A5A=100,90,30,25")
            cd = co.read_bytes() if co.exists() else b""
            ctx.step("pdf converts the real Chrome PDF (exit 0)", r.returncode == 0 and bool(cd), r.stdout + r.stderr)
            if cd:
                body = strip_strings(text_of(cd))
                orig = strip_strings(text_of(cp.read_bytes()))
                ctx.step("Chrome PDF: it had RGB before, and no rg/RG is left after; k and K are there",
                         re.search(rb"\brg\b", orig) and not re.search(rb"\b(rg|RG)\b", body) and re.search(rb"\bk\b", body), body[:500])
                ctx.step("Chrome PDF: the black panel and black text are '0 0 0 1 k'", b"0 0 0 1 k" in body, body[:500])
                ctx.step("Chrome PDF: both --map colours appear verbatim",
                         b"0 0.8 0.95 0 k" in body and b"1 0.9 0.3 0.25 k" in body, body[:800])
                ctx.step("Chrome PDF: structure is valid and the file differs", cd != cp.read_bytes() and not structure_problems(cd),
                         structure_problems(cd))
                ctx.step("Chrome PDF: fonts are still embedded", b"FontFile" in cd)
                r = ctx.py(cmyk, "check", co, "--cmyk")
                ctx.step("Chrome PDF: check --cmyk passes after, fails before",
                         r.returncode == 0 and ctx.py(cmyk, "check", cp, "--cmyk").returncode == 1, r.stdout + r.stderr)
                try:
                    try:
                        import pymupdf as fitz
                    except ImportError:
                        import fitz
                except ImportError:
                    ctx.skip("rendering both PDFs to compare them", "PyMuPDF is not installed")
                else:
                    def mean(path):
                        pm = fitz.open(str(path))[0].get_pixmap(dpi=40, alpha=False)
                        s = pm.samples
                        n = pm.width * pm.height
                        return [sum(s[i::3]) / n for i in range(3)], len(set(s[i:i + 3] for i in range(0, len(s), 3)))
                    (m0, u0), (m1, u1) = mean(cp), mean(co)
                    ctx.step("both PDFs render: the converted page is not blank and its mean colour is close to the original",
                             u1 > 3 and max(abs(a - b) for a, b in zip(m0, m1)) < 45, (m0, m1, u0, u1))

    # --- swatches --------------------------------------------------------------------------------------
    sv = ctx.out / "proof.svg"
    r = ctx.py(cmyk, "swatches", "#D9A02E", "#00FF00", "--out", sv)
    try:
        root = ET.fromstring(sv.read_text(encoding="utf-8"))
        txt = " ".join(root.itertext()) + sv.read_text(encoding="utf-8")
    except (ET.ParseError, OSError):
        txt = ""
    ctx.step("swatches writes an SVG strip with each screen colour, the printed estimate and the CMYK numbers",
             r.returncode == 0 and "#D9A02E" in txt.upper() and "#00FF00" in txt.upper() and "<rect" in txt
             and len(re.findall(r"CMYK \d+ \d+ \d+ \d+", " ".join(root.itertext()))) == 2 and "shift" in txt.lower(), r.stdout + r.stderr + txt[:300])

    # --- the docstring defends the model, and names the data source ----------------------------------
    code = cmyk.read_text(encoding="utf-8")
    ctx.step("cmyk.py names its press data source (a URL) and says what is outside the tool",
             "registry.color.org" in code and re.search(r"(?i)ICC profiles", code) and re.search(r"(?i)spot colou?rs?|Pantone", code))

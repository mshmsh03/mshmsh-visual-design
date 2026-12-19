"""scan_check.py: every QR code and barcode in an exported image, read back the way a phone or a shop
scanner would. The images are drawn here at known sizes: a QR code 25 modules across at 10 pixels a
module, saved at 300 dpi, is 21.2 mm wide; an EAN-13 at 8 pixels a module, saved at 600 dpi, has 0.339 mm
modules, 103% of GS1's 0.33 mm."""
import json
import re


def qr_modules(zx, Image, text, ec="M"):
    """The code's modules, one pixel each (0 dark, 255 light), as zxing-cpp's own writer makes them."""
    b = zx.create_barcode(text, zx.BarcodeFormat.QRCode, ec_level=ec)
    m = b.to_image(scale=1, add_quiet_zones=False)
    return Image.frombytes("L", (m.shape[1], m.shape[0]), bytes(memoryview(m)))


def put_qr(Image, img, mods, at, px, colour=(0, 0, 0)):
    from PIL import ImageOps
    mask = ImageOps.invert(mods.resize((mods.width * px, mods.height * px), Image.NEAREST))
    img.paste(colour, at, mask)


def put_ean(draw, bits, at, unit, height, colour=(0, 0, 0)):
    x0, y0 = at
    for i, b in enumerate(bits):
        if b == "1":
            draw.rectangle([x0 + i * unit, y0, x0 + (i + 1) * unit - 1, y0 + height], fill=colour)


def run(ctx):
    try:
        import zxingcpp as zx
        from PIL import Image, ImageDraw
    except ImportError:
        ctx.skip("scan_check.py", "zxing-cpp and Pillow are not installed (python -m pip install zxing-cpp pillow)")
        return
    sc = ctx.sd / "scripts" / "scan_check.py"
    e = ctx.load("ean13")
    menu = qr_modules(zx, Image, "https://example.org/menu")

    def save(name, img, dpi=300):
        path = ctx.out / name
        img.save(path, dpi=(dpi, dpi)) if dpi else img.save(path)
        return path

    def qr_page(name, px=10, colour=(0, 0, 0), dpi=300, crowd=None, mods=menu, size=(900, 900)):
        img = Image.new("RGB", size, "white")
        put_qr(Image, img, mods, (300, 300), px, colour)
        if crowd is not None:  # a dark bar `crowd` modules to the right of the code
            x = 300 + mods.width * px + crowd * px
            ImageDraw.Draw(img).rectangle([x, 250, x + 40, 300 + mods.height * px + 50], fill="black")
        return save(name, img, dpi)

    clean = qr_page("scan-clean.png")
    r = ctx.py(sc, clean)
    o = r.stdout + r.stderr
    ctx.step("scan_check.py reads the QR code and prints what it says", r.returncode == 0 and "https://example.org/menu" in o, o)
    ctx.step("... its printed size at the file's 300 dpi (21.2 mm, 25 modules)", "21.2 mm" in o and "25 x 25" in o, o)
    ctx.step("... its contrast grade (black on white: A)", "grade A" in o, o)
    ctx.step("... and that a phone at ten times its width still reads it", "phone" in o.lower() and "reads" in o, o)

    r = ctx.py(sc, clean, "--expect", "https://example.org/menu")
    ctx.step("--expect with the right link passes", r.returncode == 0, r.stdout + r.stderr)
    r = ctx.py(sc, clean, "--expect", "https://example.org/order")
    o = r.stdout + r.stderr
    ctx.step("--expect with another link fails and shows what the code really says",
             r.returncode == 1 and "https://example.org/order" in o and "https://example.org/menu" in o, o)

    r = ctx.py(sc, qr_page("scan-small.png", px=3))
    o = r.stdout + r.stderr
    ctx.step("a 6.4 mm QR code reads but gets a size warning naming the guides' 20 mm",
             r.returncode == 0 and "6.4 mm" in o and "20 mm" in o, o)

    r = ctx.py(sc, qr_page("scan-pale.png", colour=(208, 208, 208)))
    o = r.stdout + r.stderr
    ctx.step("pale grey modules (#D0D0D0, 37% contrast) fail at grade D", r.returncode == 1 and "grade D" in o, o)

    # A small black logo in the middle (3 x 3 modules) is not the code's contrast: its modules stay pale.
    logo = qr_page("scan-pale-logo.png", colour=(208, 208, 208))
    img = Image.open(logo)
    ImageDraw.Draw(img).rectangle([410, 410, 439, 439], fill="black")
    img.save(logo, dpi=(300, 300))
    r = ctx.py(sc, logo)
    o = r.stdout + r.stderr
    ctx.step("... and a small black logo in the middle doesn't lift them: still grade D", r.returncode == 1 and "grade D" in o, o)

    r = ctx.py(sc, qr_page("scan-crowded.png", crowd=1))
    o = r.stdout + r.stderr
    ctx.step("a dark shape one module from the code fails the four-module quiet zone",
             r.returncode == 1 and "quiet zone" in o.lower(), o)
    r = ctx.py(sc, qr_page("scan-roomy.png", crowd=5))
    ctx.step("... and five modules away it passes", r.returncode == 0, r.stdout + r.stderr)

    r = ctx.py(sc, qr_page("scan-edge.png", size=(570, 570)))
    o = r.stdout + r.stderr
    ctx.step("a code two modules from the edge of the piece fails: its quiet zone would be cut off",
             r.returncode == 1 and "edge of the piece" in o, o)

    long_link = "https://example.org/" + "a" * 300
    dense = qr_modules(zx, Image, long_link, ec="H")
    r = ctx.py(sc, qr_page("scan-dense.png", px=6, mods=dense, size=(1400, 1400)))
    o = r.stdout + r.stderr
    ctx.step("a 93-module code that reads in the file fails the phone test (too dense)",
             r.returncode == 1 and long_link in o and "phone" in o.lower(), o)

    # EAN-13 at 600 dpi: 8 px a module is 0.339 mm (103%).
    bits = e.modules("4006381333931")

    def ean_page(name, unit=8, colour=(0, 0, 0)):
        img = Image.new("RGB", (1400, 900), "white")
        put_ean(ImageDraw.Draw(img), bits, (200, 200), unit, 500, colour)
        return save(name, img, 600)

    r = ctx.py(sc, ean_page("scan-ean-blue.png", colour=(31, 58, 147)))
    o = r.stdout + r.stderr
    ctx.step("dark blue EAN-13 bars read as 4006381333931 at 103%, grade A in red light",
             r.returncode == 0 and "4006381333931" in o and "103%" in o and "grade A" in o, o)
    r = ctx.py(sc, ean_page("scan-ean-red.png", colour=(230, 30, 30)))
    o = r.stdout + r.stderr
    ctx.step("red bars read in the file but fail: a shop scanner's red light can't see them",
             r.returncode == 1 and "4006381333931" in o and "red" in o.lower() and re.search(r"grade [DF]\b", o), o)
    r = ctx.py(sc, ean_page("scan-ean-small.png", unit=3))
    o = r.stdout + r.stderr
    ctx.step("an EAN-13 at 38% fails GS1's 80 to 200%", r.returncode == 1 and "38%" in o and "80" in o, o)

    plain = qr_page("scan-nodpi.png", dpi=None)
    r = ctx.py(sc, plain)
    o = r.stdout + r.stderr
    ctx.step("a file without a resolution is read at 300 dpi, and says so", "300 dpi" in o and "21.2 mm" in o, o)
    r = ctx.py(sc, plain, "--dpi", "600")
    ctx.step("... and --dpi 600 halves the size (10.6 mm)", "10.6 mm" in r.stdout, r.stdout + r.stderr)

    r = ctx.py(sc, save("scan-empty.png", Image.new("RGB", (400, 400), "white")))
    ctx.step("an image with no code fails and says none was found",
             r.returncode == 1 and "no qr code or barcode" in (r.stdout + r.stderr).lower(), r.stdout + r.stderr)

    r = ctx.py(sc, clean, "--json")
    try:
        d = json.loads(r.stdout)
        code = d["files"][0]["codes"][0]
    except (ValueError, KeyError, IndexError):
        code = {}
    ctx.step("--json gives each code's text, size, grade and phone result",
             code.get("text") == "https://example.org/menu" and abs(code.get("mm", 0) - 21.17) < 0.05
             and code.get("grade") == "A" and code.get("phone") is True, r.stdout + r.stderr)

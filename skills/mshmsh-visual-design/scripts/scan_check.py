#!/usr/bin/env python3
"""
scan_check.py - read back every QR code and barcode in an exported piece, the way a phone or a shop
scanner would, before it goes to print or online.

    python scan_check.py poster.png
    python scan_check.py menu-front.png menu-back.png --expect https://example.org/menu
    python scan_check.py label.png --dpi 600 --json

For each code it prints what the code says (a placeholder or an old link is the mistake this catches
most), its printed size from the file's resolution, and three checks:

- Contrast, graded the way ISO/IEC 15415 and 15416 grade symbol contrast: A at 70% or more, B 55%,
  C 40%, D 20%, F below. Print scanners need C or better (GS1 asks retail barcodes for an overall C).
  Barcodes are measured in red light, as shop scanners read them (GS1: 670 nm; here the red channel),
  which is why red, orange or yellow bars fail however dark they look on screen; QR codes in white
  light, as phones read them. This is the file's contrast: ink on paper prints lower, so aim above C.
- The quiet zone: no dark mark, and not the edge of the piece, within 4 modules of a QR code, or in the
  11 modules left and 7 right of an EAN-13 or UPC-A.
- A phone at 10 times the code's width. A 12-megapixel phone with a 70 degree view sees any code about
  285 pixels across from that distance, whatever its printed size. The code is shrunk to that, softened
  (a 2-pixel blur, for focus, a hand that moves and the camera's own processing) and read again. Tried
  on zxing's own codes: 49 modules across still read, 77 (a version 15 code, about 200 characters at the
  highest error correction) do not. A code too dense for its link fails here: shorten the link, lower
  the error correction, or print it larger and expect people to come closer.

Sizes: a QR code under 20 mm gets a warning (references/print.md and packaging.md ask about 2 x 2 cm),
with the distance it reads from (about 10 times its width). An EAN-13 or UPC-A outside GS1's 80 to 200%
of its 0.33 mm module fails.

The resolution comes from the file (PNG pHYs, JPEG density); a file without one is read at 300 dpi, and
--dpi overrides both. For a PDF, export the page as a PNG first (scripts/shoot.mjs, or a viewer at
300 dpi).

Exit code: 0 every code reads and passes; 1 a code fails, no code was found, or an --expect text is
missing; 2 it could not run (no zxing-cpp or Pillow, an unreadable file).

What it is not: a verifier. A printed proof scanned with two phones, and the shop's own scanner for a
retail barcode, are still the test (references/packaging.md section 7).

Needs zxing-cpp and Pillow (python -m pip install zxing-cpp pillow). Python 3.8+.
"""
import argparse
import json
import math
import sys

try:
    import zxingcpp
    from PIL import Image, ImageFilter
except ImportError:
    sys.stderr.write("scan_check.py needs zxing-cpp and Pillow: python -m pip install zxing-cpp pillow\n")
    sys.exit(2)

MATRIX = {"QRCode", "MicroQRCode", "RMQRCode", "DataMatrix", "Aztec", "MaxiCode", "PDF417", "CompactPDF417",
          "MicroPDF417"}
RETAIL_MODULES = {"EAN13": 95, "UPCA": 95, "EAN8": 67, "UPCE": 51}  # GS1 X-dimension 0.33 mm at 100%
GRADES = [(0.70, "A"), (0.55, "B"), (0.40, "C"), (0.20, "D")]
PHONE_PX = 285  # 4000 px across a 70 degree view, at 10x the code's width: 4000 / (20 * tan 35 degrees)
PHONE_BLUR = 2.0
QR_MIN_MM = 20.0


def lin(v):
    v /= 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


LIN = [lin(v) for v in range(256)]


def channel(img, red):
    """Linear light per pixel: the red channel (a scanner's red light) or luminance (a phone)."""
    r, g, b = img.convert("RGB").split()
    if red:
        return r.point(lambda v: round(LIN[v] * 255))
    lr, lg, lb = (c.point(lambda v: round(LIN[v] * 255)) for c in (r, g, b))
    return Image.merge("RGB", (lr, lg, lb)).convert("L", (0.2126, 0.7152, 0.0722, 0))


def percentile(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(q * len(values)))] if values else 0


def grade(sc):
    return next((g for limit, g in GRADES if sc >= limit), "F")


def name_of(fmt):
    return getattr(fmt, "name", str(fmt).split(".")[-1]).replace(" ", "")


def qr_modules(result):
    version = str((result.extra or {}).get("Version", "")) if isinstance(result.extra, dict) else ""
    return 17 + 4 * int(version) if version.isdigit() else None


def check_code(img, result, dpi, light):
    fmt = name_of(result.format)
    p = result.position
    corners = [p.top_left, p.top_right, p.bottom_right, p.bottom_left]
    xs, ys = [c.x for c in corners], [c.y for c in corners]
    code = {"format": fmt, "text": result.text, "problems": [], "warnings": []}
    matrix = fmt in MATRIX
    square = abs(math.sin(math.radians(2 * (result.orientation or 0)))) < 0.05

    # Where to measure: the code's box (a linear code's box is its scan lines, a few rows at least).
    x0, x1 = max(0, int(min(xs))), min(img.width - 1, int(math.ceil(max(xs))))
    y0, y1 = max(0, int(min(ys))), min(img.height - 1, int(math.ceil(max(ys))))
    if y1 - y0 < 4:
        y0, y1 = max(0, y0 - 2), min(img.height - 1, y1 + 2)
    box = light.crop((x0, y0, x1 + 1, y1 + 1))
    values = list(box.getdata())
    dark, bright = percentile(values, 0.10) / 255, percentile(values, 0.90) / 255
    sc = max(0.0, bright - dark)
    code["contrast"], code["grade"], code["light"] = round(sc, 3), grade(sc), "white" if matrix else "red"

    # The width: a QR code's corners lie just past its last module; a barcode's right corner sits on its
    # last bar, so a square barcode is measured from its first dark pixel to its last along the scan line.
    width_px = math.hypot(p.top_right.x - p.top_left.x, p.top_right.y - p.top_left.y)
    if not matrix and square:
        row = (y0 + y1) // 2
        reach = int(width_px / 40) + 2
        line = list(light.crop((max(0, x0 - reach), row, min(img.width, x1 + reach + 1), row + 1)).getdata())
        bars = [i for i, v in enumerate(line) if v < (dark + bright) / 2 * 255]
        if bars:
            width_px = bars[-1] - bars[0] + 1
    mm = width_px / dpi * 25.4
    code["mm"] = round(mm, 2)
    modules = qr_modules(result) if fmt == "QRCode" else RETAIL_MODULES.get(fmt)
    module_px = width_px / modules if modules else None
    code["modules"] = modules
    code["module_mm"] = round(module_px / dpi * 25.4, 3) if module_px else None
    if code["grade"] in ("D", "F"):
        why = "contrast %d%% in %s light: grade %s; print scanners need grade C (40%%) or better" % (
            round(sc * 100), code["light"], code["grade"])
        if not matrix:
            why += ". Red, orange and yellow look as light as the paper in a scanner's red light: use black, or a dark blue, green or brown"
        code["problems"].append(why)

    # The quiet zone, where the module size is known and the code sits square.
    code["quiet_zone"] = None
    if module_px and square:
        threshold = (dark + bright) / 2 * 255
        if fmt == "QRCode":
            q = 4 * module_px
            near = (x0 - q, y0 - q, x1 + q, y1 + q)
            bands = [(near[0], near[1], near[2], y0 - module_px / 2), (near[0], y1 + module_px / 2, near[2], near[3]),
                     (near[0], near[1], x0 - module_px / 2, near[3]), (x1 + module_px / 2, near[1], near[2], near[3])]
            needed = "4 modules all round"
        else:
            bands = [(x0 - 11 * module_px, y0, x0 - module_px / 2, y1), (x1 + module_px / 2, y0, x1 + 7 * module_px, y1)]
            needed = "11 modules left and 7 right"
        off_edge, marks, total = False, 0, 0
        for bx0, by0, bx1, by1 in bands:
            if bx0 < 0 or by0 < 0 or bx1 > img.width or by1 > img.height:
                off_edge = True
            cx0, cy0 = max(0, int(bx0)), max(0, int(by0))
            cx1, cy1 = min(img.width, int(math.ceil(bx1))), min(img.height, int(math.ceil(by1)))
            if cx1 > cx0 and cy1 > cy0:
                band = list(light.crop((cx0, cy0, cx1, cy1)).getdata())
                marks += sum(1 for v in band if v < threshold)
                total += len(band)
        code["quiet_zone"] = not off_edge and marks <= 0.002 * max(total, 1)
        if off_edge:
            code["problems"].append("quiet zone: the code is closer than %s to the edge of the piece" % needed)
        elif not code["quiet_zone"]:
            code["problems"].append("quiet zone: dark marks within the %s the code needs clear" % needed)

    # A phone at 10x the code's width sees it about PHONE_PX pixels across, a little soft.
    code["phone"] = None
    if matrix:
        margin = max(4 * module_px if module_px else 0, 0.15 * width_px)
        crop = img.crop((max(0, int(x0 - margin)), max(0, int(y0 - margin)),
                         min(img.width, int(x1 + margin) + 1), min(img.height, int(y1 + margin) + 1)))
        scale = PHONE_PX / width_px
        small = crop.convert("L").resize((max(1, round(crop.width * scale)), max(1, round(crop.height * scale))),
                                         Image.LANCZOS).filter(ImageFilter.GaussianBlur(PHONE_BLUR))
        code["phone"] = any(r.text == result.text for r in zxingcpp.read_barcodes(small))
        if not code["phone"]:
            code["problems"].append("a phone at 10 times its width can't read it: %s modules across are too many "
                                    "for a phone's view; shorten the link, lower the error correction, or print it "
                                    "larger and expect people to come closer" % (modules or "its"))

    if fmt == "QRCode" and mm < QR_MIN_MM:
        code["warnings"].append("%.1f mm: smaller than the guides' 20 mm; reads from about %d cm away"
                                % (mm, round(mm)))
    if fmt in RETAIL_MODULES:
        magnification = (module_px / dpi * 25.4) / 0.33 * 100
        code["magnification"] = round(magnification)
        if not 80 <= round(magnification) <= 200:
            code["problems"].append("%d%% of GS1's size: EAN and UPC must be 80 to 200%% (0.264 to 0.66 mm modules)"
                                    % round(magnification))
    return code


def describe(code):
    lines = ["  %s: %s" % (code["format"], code["text"])]
    size = "%.1f mm wide" % code["mm"]
    if code["format"] == "QRCode" and code["modules"]:
        size += " (%d x %d modules, %.2f mm each); reads from up to about %d cm away" % (
            code["modules"], code["modules"], code["module_mm"], round(code["mm"]))
    if code.get("magnification") is not None:
        size += " (%d%% of GS1's size, %.3f mm modules)" % (code["magnification"], code["module_mm"])
    lines.append("    " + size)
    lines.append("    contrast %d%% in %s light: grade %s (ISO/IEC %s symbol contrast)" % (
        round(code["contrast"] * 100), code["light"], code["grade"], "15415" if code["light"] == "white" else "15416"))
    if code["quiet_zone"] is True:
        lines.append("    quiet zone: clear")
    if code["phone"] is True:
        lines.append("    a phone at 10 times its width (%d px across, softened): reads" % PHONE_PX)
    lines += ["    warning: " + w for w in code["warnings"]]
    lines += ["    FAIL: " + p for p in code["problems"]]
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+", help="exported PNG, JPEG or WebP files")
    ap.add_argument("--dpi", type=float, help="the resolution to measure at (default: the file's, else 300)")
    ap.add_argument("--expect", action="append", default=[], help="a text a code must say (repeatable)")
    ap.add_argument("--json", action="store_true", help="print the results as JSON")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    files, found = [], []
    for path in a.images:
        try:
            img = Image.open(path)
            img.load()
        except (OSError, ValueError) as error:
            sys.stderr.write("cannot read %s: %s\n" % (path, error))
            sys.exit(2)
        file_dpi = (img.info.get("dpi") or (0, 0))[0]
        dpi, dpi_from = (a.dpi, "--dpi") if a.dpi else (float(file_dpi), "file") if file_dpi and file_dpi > 1 else (300.0, "assumed")
        rgb = img.convert("RGB")
        results = zxingcpp.read_barcodes(rgb)
        lights = {}
        codes = []
        for result in results:
            red = name_of(result.format) not in MATRIX
            if red not in lights:
                lights[red] = channel(rgb, red)
            codes.append(check_code(rgb, result, dpi, lights[red]))
        found += [c["text"] for c in codes]
        files.append({"file": path, "dpi": round(dpi, 1), "dpi_from": dpi_from, "codes": codes})

    missing = [t for t in a.expect if t not in found]
    failed = any(c["problems"] for f in files for c in f["codes"]) or not found or missing
    if a.json:
        print(json.dumps({"files": files, "missing": missing, "ok": not failed}, indent=1, ensure_ascii=False))
    else:
        for f in files:
            note = {"file": "", "--dpi": ", from --dpi", "assumed": ": no resolution in the file, read at 300 dpi (--dpi to set it)"}[f["dpi_from"]]
            print("%s (%g dpi%s)" % (f["file"], f["dpi"], note))
            if not f["codes"]:
                print("  no QR code or barcode found")
            for code in f["codes"]:
                print("\n".join(describe(code)))
        for text in missing:
            print("FAIL: no code says %s (found: %s)" % (text, ", ".join(found) or "none"))
        total = sum(len(f["codes"]) for f in files)
        print("%d code%s read; %s" % (total, "" if total == 1 else "s",
                                       "check the FAIL lines" if failed else "all fine"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

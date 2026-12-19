#!/usr/bin/env python3
"""
ean13.py - check a GTIN-13 and draw its EAN-13 barcode as an SVG at exact millimetre size.

For the client's real GS1 number only. It never invents a number. A wrong check digit almost
always means a typo in the brief, so the script stops and says which digit it expected.

Usage:
    python ean13.py 626123456789          # 12 digits: computes and appends the check digit
    python ean13.py 6261234567893         # 13 digits: verifies the check digit
    python ean13.py 6261234567893 --mag 100 --out barcode.svg
    python ean13.py 6261234567893 --mag 80 --no-text --out small.svg
    python ean13.py --check 6261234567893   # only verify, print the sizes, write nothing

Options:
    --mag N        magnification in percent, 80 to 200 (default 100). Nominal module 0.33 mm.
    --out FILE     write the SVG here (default: ean13-<number>.svg)
    --no-text      leave out the human-readable digits (only if the pack prints them elsewhere)
    --font NAME    font for the digits (default: OCR-B with monospace fallbacks)
    --bar COLOUR   bar colour (default #000000). Dark colours only: black, dark blue, dark green, dark
                   brown. Red, orange and yellow bars are refused (the scanner reads with red light).
    --ground WHAT  what is behind the bars: white (a white box, the default), none (no box: the bars sit
                   straight on the pack colour) or a colour like #E85D04 (that colour is drawn). Dark
                   bars read on a white, yellow, orange or red ground; a dark ground is refused.
    --bar-height MM  bar height in mm. Never below GS1's minimum for the size (22.86 mm at 100%).
    --label WxH    the label's size in mm: refuses if the symbol does not fit, and says what would.
    --check        verify and print sizes only

Sizes follow the GS1 General Specifications: at 100% the symbol is 37.29 mm wide including the
quiet zones (11 modules left, 7 right), bars are 22.86 mm tall (GS1 fails a shorter bar: 18.29 mm at
80%, 27.43 mm at 120%, 45.72 mm at 200%), guard bars 1.65 mm longer, and the whole symbol with digits
is 25.93 mm tall. Everything scales with --mag. Bars are drawn at nominal width: ask the printer
whether they want bar width reduction for their press, and test-scan the printed proof.
Source of the sizes: GS1 Canada, EAN/UPC Symbol Reference, gs1ca.org (see packaging.md section 7).
"""
import argparse
import re
import sys

L = ["0001101", "0011001", "0010011", "0111101", "0100011",
     "0110001", "0101111", "0111011", "0110111", "0001011"]
G = ["0100111", "0110011", "0011011", "0100001", "0011101",
     "0111001", "0000101", "0010001", "0001001", "0010111"]
R = ["1110010", "1100110", "1101100", "1000010", "1011100",
     "1001110", "1010000", "1000100", "1001000", "1110100"]
PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
          "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]

MODULE_MM = 0.33          # X-dimension at 100%
QZ_LEFT, QZ_RIGHT = 11, 7  # quiet zones in modules
BAR_MM = 22.86            # bar height at 100%: also GS1's minimum (a shorter bar fails as "truncation")
GUARD_EXTRA_MM = 1.65     # guard bars extend 5 modules further down
TOTAL_H_MM = 25.93        # whole symbol with digits at 100%
DIGIT_MM = 2.75           # digit height at 100% (GS1 recommends OCR-B)


def check_digit(first12):
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return (10 - total % 10) % 10


def modules(code):
    first, left, right = int(code[0]), code[1:7], code[7:13]
    bits = "101"
    for digit, kind in zip(left, PARITY[first]):
        bits += (L if kind == "L" else G)[int(digit)]
    bits += "01010"
    for digit in right:
        bits += R[int(digit)]
    bits += "101"
    assert len(bits) == 95
    return bits


def guard_positions():
    # module indexes (within the 95) that belong to the start, centre and end guards
    return set(range(0, 3)) | set(range(45, 50)) | set(range(92, 95))


def min_bar_mm(mag):
    """GS1's smallest allowed bar height at this magnification, in mm (18.29 at 80%, 22.86 at 100%)."""
    return round(BAR_MM * mag / 100.0 + 1e-9, 2)


def symbol_mm(mag, text=True):
    """Width and height in mm of the whole symbol (quiet zones and digits included) at this magnification."""
    s = mag / 100.0
    return (QZ_LEFT + 95 + QZ_RIGHT) * MODULE_MM * s, (TOTAL_H_MM if text else BAR_MM + GUARD_EXTRA_MM) * s


def red_of(colour):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", colour.strip())
    return int(m.group(1)[0:2], 16) if m else None


def looks_unscannable(colour):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", colour.strip())
    if not m:
        return False
    r, g, b = (int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    reddish = r > 150 and r > g + 40 and r > b + 40
    return lum > 110 or reddish


def build_svg(code, mag, text=True, font=None, bar="#000000", ground="#FFFFFF", bar_height=None):
    s = mag / 100.0
    x = MODULE_MM * s
    width = (QZ_LEFT + 95 + QZ_RIGHT) * x
    height = (TOTAL_H_MM if text else BAR_MM + GUARD_EXTRA_MM) * s
    bar_h = BAR_MM * s
    if bar_height and bar_height > bar_h:            # taller bars are fine, shorter ones never get here
        height += bar_height - bar_h
        bar_h = bar_height
    guard_h = bar_h + GUARD_EXTRA_MM * s
    bits = modules(code)
    guards = guard_positions()

    rects = []
    i = 0
    while i < 95:
        if bits[i] == "1":
            j = i
            while j < 95 and bits[j] == "1":
                j += 1
            is_guard = i in guards
            h = guard_h if is_guard else bar_h
            rects.append(f'<rect x="{(QZ_LEFT + i) * x:.4f}" y="0" width="{(j - i) * x:.4f}" height="{h:.4f}"/>')
            i = j
        else:
            i += 1

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.3f}mm" height="{height:.3f}mm" '
        f'viewBox="0 0 {width:.4f} {height:.4f}" shape-rendering="crispEdges">',
        f'<title>EAN-13 {code} at {mag:g}%</title>',
    ]
    if ground:                                       # None: no box, the bars sit straight on the pack colour
        parts.append(f'<rect width="{width:.4f}" height="{height:.4f}" fill="{ground}"/>')
    parts.append(f'<g fill="{bar}">' + "".join(rects) + "</g>")
    if text:
        fam = font or "OCR-B, 'OCR B', 'OCR-B 10 BT', 'Courier New', monospace"
        size = DIGIT_MM * s / 0.72          # cap height of OCR-like faces is about 0.72 em
        base = bar_h + 0.3 * s + DIGIT_MM * s
        style = f'font-family:{fam};font-size:{size:.3f}px;fill:{bar}'
        # first digit in the left quiet zone, then two groups of six centred under their halves
        parts.append(f'<text x="{(QZ_LEFT - 1.2) * x:.4f}" y="{base:.4f}" text-anchor="end" style="{style}">{code[0]}</text>')
        left_c = (QZ_LEFT + 3 + 21) * x
        right_c = (QZ_LEFT + 50 + 21) * x
        group_w = 40 * x
        for centre, digits in ((left_c, code[1:7]), (right_c, code[7:13])):
            parts.append(f'<text x="{centre:.4f}" y="{base:.4f}" text-anchor="middle" textLength="{group_w:.4f}" '
                         f'lengthAdjust="spacing" style="{style}">{digits}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n", width, height


def main():
    ap = argparse.ArgumentParser(description="Check a GTIN-13 and draw its EAN-13 barcode as SVG.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("number", help="12 digits (check digit added) or 13 digits (check digit verified)")
    ap.add_argument("--mag", type=float, default=100.0)
    ap.add_argument("--out")
    ap.add_argument("--no-text", action="store_true")
    ap.add_argument("--font")
    ap.add_argument("--bar", default="#000000")
    ap.add_argument("--ground", default="white", help="white (default), none, or a colour like #E85D04")
    ap.add_argument("--bar-height", metavar="MM", help="bar height in mm (never below GS1's minimum)")
    ap.add_argument("--label", metavar="WxH", help="the label size in mm, like 40x30")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    raw = re.sub(r"[\s-]", "", a.number)
    if not raw.isdigit() or len(raw) not in (12, 13):
        print(f"Not a GTIN-13: '{a.number}'. Give 12 or 13 digits (spaces and dashes are ignored).", file=sys.stderr)
        sys.exit(2)
    if len(raw) == 12:
        code = raw + str(check_digit(raw))
        print(f"Check digit computed: {code[-1]}  ->  {code}")
    else:
        expected = check_digit(raw[:12])
        if int(raw[-1]) != expected:
            print(f"Check digit is wrong: {raw} ends in {raw[-1]}, but the first 12 digits need {expected} "
                  f"({raw[:12]}{expected}). This is usually a typo in the number: confirm it with the client.",
                  file=sys.stderr)
            sys.exit(1)
        code = raw
        print(f"Check digit OK: {code}")
    if code.startswith("952"):
        print("Note: prefix 952 is GS1's range for demonstrations and examples, never for real products.")

    if not 80 <= a.mag <= 200:
        print(f"Magnification {a.mag:g}% is outside the GS1 retail range of 80 to 200%.", file=sys.stderr)
        sys.exit(2)
    if a.mag < 100:
        print(f"Warning: {a.mag:g}% leaves little print tolerance; use 100% if the pack has room.")
    if looks_unscannable(a.bar):
        print(f"The bars can't be {a.bar}: the scanner reads with red light, so red, orange and yellow bars (and "
              f"any light colour) disappear. Use black, or a dark blue, green or brown.", file=sys.stderr)
        sys.exit(2)

    need = min_bar_mm(a.mag)
    bar_height = None
    if a.bar_height is not None:
        try:
            bar_height = float(a.bar_height)
        except ValueError:
            print(f"--bar-height must be a number of millimetres, like 22.86 (you wrote '{a.bar_height}').", file=sys.stderr)
            sys.exit(2)
        if bar_height < need:
            print(f"Bars {bar_height:g} mm tall are too short: GS1 fails a barcode whose bars are shorter than "
                  f"{need:.2f} mm at {a.mag:g}%. Make the bars at least {need:.2f} mm tall, or leave --bar-height out "
                  f"and the script draws them at the right height.", file=sys.stderr)
            sys.exit(2)

    w, h = symbol_mm(a.mag, text=not a.no_text)
    if bar_height and bar_height > need:
        h += bar_height - BAR_MM * a.mag / 100.0
    if a.label:
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)\s*(?:mm)?\s*", a.label)
        if not m or float(m.group(1)) <= 0 or float(m.group(2)) <= 0:
            print(f"--label must be the label size in millimetres, like 40x30 (you wrote '{a.label}').", file=sys.stderr)
            sys.exit(2)
        lw, lh = float(m.group(1)), float(m.group(2))
        if w > lw + 1e-9 or h > lh + 1e-9:
            w1, h1 = symbol_mm(100, text=not a.no_text)
            top = int(min(lw / w1, lh / h1) * 100 + 1e-9)
            w80, h80 = symbol_mm(80, text=not a.no_text)
            msg = (f"The label is too small for this barcode at {a.mag:g}%: the symbol needs {w:.2f} x {h:.2f} mm "
                   f"(quiet zones and digits included) and the label is {lw:g} x {lh:g} mm. ")
            if top >= 80:
                msg += f"It fits at {top}%: use --mag {top}."
            else:
                msg += (f"Even at 80% it needs {w80:.2f} x {h80:.2f} mm. Don't shorten the bars (GS1 fails them as too "
                        f"short): put the barcode on another, bigger pack face, or use a bigger label.")
            print(msg, file=sys.stderr)
            sys.exit(2)
        print(f"The label ({lw:g} x {lh:g} mm) fits the barcode at {a.mag:g}% ({w:.2f} x {h:.2f} mm).")

    ground = a.ground.strip()
    ground_fill = "#FFFFFF"
    if ground.lower() == "none":
        ground_fill = None
        print("Bars straight on the pack colour: keep that ground one flat colour (no photo, pattern or gradient) "
              "under the bars and the quiet zones, and test-scan the printed proof.")
    elif ground.lower() != "white":
        gr, br = red_of(ground), red_of(a.bar)
        if gr is None:
            print(f"--ground must be white, none or a colour like #E85D04 (you wrote '{a.ground}').", file=sys.stderr)
            sys.exit(2)
        gap = gr - (br if br is not None else 0)
        if gap < 100:
            print(f"The bars can't be read on a {ground} ground: the scanner sees both as dark (its red light "
                  f"is not reflected back). Bars read on a white, yellow, orange or red ground; use one of those, "
                  f"or a lighter ground.", file=sys.stderr)
            sys.exit(2)
        if gap < 150:
            print(f"Warning: a {ground} ground is only a little lighter than the bars to a scanner. "
                  f"Test-scan the printed proof before the run.")
        ground_fill = "#" + ground.lstrip("#").upper()
        print(f"Bars on a {ground_fill} ground: the box behind them is drawn in that colour. "
              f"Keep it flat, with no pattern or photo.")

    svg, w, h = build_svg(code, a.mag, text=not a.no_text, font=a.font, bar=a.bar, ground=ground_fill,
                          bar_height=bar_height)
    x = MODULE_MM * a.mag / 100
    print(f"Size at {a.mag:g}%: {w:.2f} x {h:.2f} mm (module {x:.3f} mm), quiet zones "
          f"{QZ_LEFT * x:.2f} mm left / {QZ_RIGHT * x:.2f} mm right, bar height "
          f"{max(bar_height or 0, BAR_MM * a.mag / 100):.2f} mm (GS1 needs at least {need:.2f} mm).")
    if a.check:
        return
    out = a.out or f"ean13-{code}.svg"
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {out}. Place it at 100% scale (never stretch it), keep the quiet zones clear, "
          f"print it in one solid dark ink, and test-scan the printed proof.")


if __name__ == "__main__":
    main()

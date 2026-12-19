#!/usr/bin/env python3
"""
logo_gaps.py - find hairline gaps in a logo that look fine on screen but fill in when the mark is
engraved, embossed, stamped or printed small.

Give it a PNG of the logo on a transparent or white ground (render the SVG first with scripts/shoot.mjs)
and the width the logo will have in real life:

    python logo_gaps.py logo.png --width-mm 25
    python logo_gaps.py logo.png --width-mm 25 --min-gap 0.3 --json

It works out the pixels per millimetre from the PNG's width, then finds every gap between inked areas
(and every tiny hole) narrower than --min-gap. It prints where each one is, as a box in millimetres from
the top left of the PNG, and about how wide it is. Exit code: 0 no thin gaps, 1 some found, 2 it could not
run (no Pillow, bad file, bad width).

How: a morphological closing of the inked area with a disc as wide as --min-gap. Pixels the closing fills
that were not inked are the thin gaps. The disc is an octagon built from 3x3 and cross steps, a close fit
for a disc that stays cheap. Tiny fillets that closing always leaves in a sharp inner corner are ignored.

The default 0.3 mm is a rule of thumb for engraving and emboss: line gaps of at least about 0.3 mm
(research_gd.md section 6, a designers' rule with no standard behind it). Foil and rubber stamps need
more, embroidery about 1 mm. Ask the maker for their own minimum and pass it as --min-gap.

Needs Pillow (python -m pip install pillow). Python 3.8+.
"""
import argparse
import json
import re
import sys

MAX_PPMM = 32     # resample bigger PNGs down to this: the disc stays small, so the check stays fast


def need_pillow():
    print("This check needs Pillow. Get it with:  python -m pip install pillow", file=sys.stderr)
    sys.exit(2)


def ink_mask(im, Image, ImageChops):
    """255 where something is drawn, 0 on the ground. Transparent counts as white; so does anything lighter than a mid-light grey."""
    rgba = im.convert("RGBA")
    page = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    page.alpha_composite(rgba)
    r, g, b = page.convert("RGB").split()
    darkest = ImageChops.darker(ImageChops.darker(r, g), b)       # a pale yellow still counts as ink
    return darkest.point(lambda v: 255 if v < 150 else 0)


def _steps(im, n, ImageFilter, ImageChops, grow):
    """n steps of a 3x3 square and of a cross, alternating: together an octagon of radius n."""
    pick = ImageChops.lighter if grow else ImageChops.darker
    box = ImageFilter.MaxFilter(3) if grow else ImageFilter.MinFilter(3)
    for i in range(n):
        if i % 2 == 0:
            im = im.filter(box)
        else:
            out = im
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                out = pick(out, ImageChops.offset(im, dx, dy))
            im = out
    return im


def thin_gap_pixels(mask, radius, Image, ImageFilter, ImageChops):
    """Pixels a closing by a disc of this radius fills that were not inked."""
    pad = radius + 3
    big = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad), 0)
    big.paste(mask, (pad, pad))
    closed = _steps(_steps(big, radius, ImageFilter, ImageChops, True), radius, ImageFilter, ImageChops, False)
    filled = ImageChops.subtract(closed, big)
    return filled.crop((pad, pad, pad + mask.width, pad + mask.height))


def components(filled, min_area):
    """Connected blobs of filled pixels (8 neighbours): [(x0, y0, x1, y1, area)] with area >= min_area."""
    w, h = filled.size
    data = filled.tobytes()
    todo = {m.start() for m in re.finditer(b"\xff", data)}
    out = []
    while todo:
        start = todo.pop()
        stack, area = [start], 0
        x0 = x1 = start % w
        y0 = y1 = start // w
        while stack:
            p = stack.pop()
            area += 1
            x, y = p % w, p // w
            x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h:
                        q = ny * w + nx
                        if q in todo:
                            todo.discard(q)
                            stack.append(q)
        if area >= min_area:
            out.append((x0, y0, x1 + 1, y1 + 1, area))
    return sorted(out, key=lambda c: (c[1], c[0]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("png", help="the logo as a PNG, on a transparent or white ground")
    ap.add_argument("--width-mm", type=float, required=True, help="how wide the logo will be, in mm (the PNG's full width)")
    ap.add_argument("--min-gap", type=float, default=0.3,
                    help="thinnest gap that survives, in mm (default 0.3: a rule of thumb for engraving and emboss)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args()
    if a.width_mm <= 0 or a.min_gap <= 0:
        print("--width-mm and --min-gap must be above 0.", file=sys.stderr)
        sys.exit(2)
    try:
        from PIL import Image, ImageChops, ImageFilter
    except ImportError:
        need_pillow()
    try:
        im = Image.open(a.png)
        im.load()
    except (OSError, ValueError) as e:
        print(f"Could not open {a.png} as an image: {e}", file=sys.stderr)
        sys.exit(2)

    ppmm = im.width / a.width_mm                         # from the width, never the height
    mask = ink_mask(im, Image, ImageChops)
    if ppmm > MAX_PPMM:
        f = MAX_PPMM / ppmm
        mask = mask.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.BOX).point(
            lambda v: 255 if v >= 128 else 0)
        ppmm = mask.width / a.width_mm
    radius = max(1, round(a.min_gap * ppmm / 2))
    warn = ""
    if a.min_gap * ppmm < 2:
        warn = (f"The PNG is only {ppmm:.1f} pixels per mm, too coarse to see gaps near {a.min_gap} mm. "
                f"Render it wider and run again.")

    filled = thin_gap_pixels(mask, radius, Image, ImageFilter, ImageChops)
    # closing always rounds off a sharp inner corner (about 0.2 r squared); that is not a gap
    blobs = components(filled, max(3, round(0.6 * radius * radius)))
    gaps = []
    for x0, y0, x1, y1, area in blobs:
        w_mm, h_mm = (x1 - x0) / ppmm, (y1 - y0) / ppmm
        gaps.append(dict(x_mm=round(x0 / ppmm, 2), y_mm=round(y0 / ppmm, 2), w_mm=round(w_mm, 2), h_mm=round(h_mm, 2),
                         gap_mm=round(area / ppmm ** 2 / max(w_mm, h_mm), 2)))   # area over length: about the width
    result = dict(file=a.png, width_mm=a.width_mm, pixels_per_mm=round(ppmm, 1), min_gap_mm=a.min_gap,
                  note="0.3 mm is a rule of thumb for engraving and emboss, not a standard", warning=warn, gaps=gaps)
    if a.json:
        print(json.dumps(result, indent=1))
    else:
        if warn:
            print(warn)
        if not gaps:
            print(f"No thin gaps under {a.min_gap} mm at {a.width_mm} mm wide ({ppmm:.0f} pixels per mm).")
        else:
            print(f"{len(gaps)} thin gap{'s' if len(gaps) != 1 else ''} under {a.min_gap} mm at {a.width_mm} mm wide "
                  f"(boxes in mm from the top left):")
            for g in gaps[:30]:
                print(f"  at x {g['x_mm']}, y {g['y_mm']}: {g['w_mm']} x {g['h_mm']} mm, about {g['gap_mm']:.1f} mm wide")
            if len(gaps) > 30:
                print(f"  ... and {len(gaps) - 30} more")
            print("These fill in when engraved, embossed or stamped. Open the gap to at least "
                  f"{a.min_gap} mm, join the two shapes, or ask the maker for their real minimum.")
        print("(0.3 mm is a rule of thumb for engraving and emboss, not a standard. Foil and rubber stamps need more.)")
    sys.exit(1 if gaps else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
palette.py - even steps of a colour, and the nearest step that reaches a contrast. Standard library only.

Usage:
    python palette.py ramp "#C2410C"                  # 11 steps (50 to 950), even in lightness, same hue
    python palette.py pair "#C2410C" --on "#FFF8F0"   # nearest colour of that hue that reaches 4.5:1 and 3:1
    add --json to either one for output other scripts can read

The steps are built in OKLCH (Bjorn Ottosson's OKLab, the maths CSS and colorjs.io use): lightness
changes evenly and the hue stays put. A step that does not fit on an sRGB screen at the colour's
chroma gets a lower chroma until it fits; no channel is ever clipped, so the hue does not drift.
The ramp says which steps were brought down. Contrast is WCAG 2 and comes from contrast.py.
Accepts #rgb, #rrggbb and rgb(r, g, b), as contrast.py does.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contrast  # noqa: E402

STEPS = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950)
L_TOP, L_BOTTOM = 0.97, 0.15          # lightness of step 50 and of step 950
TARGETS = (4.5, 3.0)                  # body text; large text and UI parts
GAMUT_EPS = 1e-6
NOTCH = 0.001                         # how finely pair walks the lightness


# --- OKLab (Ottosson, 2020 matrices) ---------------------------------------------------------------

def _cbrt(x):
    return math.copysign(abs(x) ** (1 / 3), x)


def _decode(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _encode(x):
    x = min(1.0, max(0.0, x))
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def _lms_to_oklab(l, m, s):
    l, m, s = _cbrt(l), _cbrt(m), _cbrt(s)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def xyz_to_oklab(x, y, z):
    return _lms_to_oklab(0.8189330101 * x + 0.3618667424 * y - 0.1288597137 * z,
                         0.0329845436 * x + 0.9293118715 * y + 0.0361456387 * z,
                         0.0482003018 * x + 0.2643662691 * y + 0.6338517070 * z)


def linear_to_oklab(r, g, b):
    return _lms_to_oklab(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
                         0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                         0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)


def oklab_to_linear(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def srgb_to_oklab(rgb):
    return linear_to_oklab(*(_decode(v) for v in rgb))


def oklch_to_oklab(l, c, h):
    return l, c * math.cos(math.radians(h)), c * math.sin(math.radians(h))


def srgb_to_oklch(rgb):
    L, a, b = srgb_to_oklab(rgb)
    c = math.hypot(a, b)
    if c < 1e-4:                       # a grey has no hue
        return L, 0.0, 0.0
    return L, c, math.degrees(math.atan2(b, a)) % 360


def _hex(lin):
    return "#%02X%02X%02X" % tuple(round(_encode(v) * 255) for v in lin)


def oklab_to_hex(L, a, b):
    return _hex(oklab_to_linear(L, a, b))


# --- fitting into sRGB by lowering chroma ------------------------------------------------------------

def _inside(lin):
    return all(-GAMUT_EPS <= v <= 1 + GAMUT_EPS for v in lin)


def fit(l, c, h):
    """The chroma to use at this lightness and hue, and the linear sRGB it gives: the wanted
    chroma if it fits on screen, otherwise the largest that does. Nothing is clipped."""
    l = min(1.0, max(0.0, l))
    lin = oklab_to_linear(*oklch_to_oklab(l, c, h))
    if _inside(lin):
        return c, lin
    lo, hi = 0.0, c
    for _ in range(32):
        mid = (lo + hi) / 2
        if _inside(oklab_to_linear(*oklch_to_oklab(l, mid, h))):
            lo = mid
        else:
            hi = mid
    return lo, oklab_to_linear(*oklch_to_oklab(l, lo, h))


def colour_at(l, c, h):
    """(hex, chroma used) for this lightness, chroma and hue."""
    used, lin = fit(l, c, h)
    return _hex(lin), used


# --- the two commands --------------------------------------------------------------------------------

def read_colour(text, what="colour"):
    try:
        rgb = contrast.parse(text)
    except ValueError:
        rgb = None
    if rgb is None or any(v > 255 for v in rgb):
        raise ValueError(f"can't read the {what} \"{text}\". Use #rrggbb, #rgb or rgb(r, g, b).")
    return rgb


def hexof(rgb):
    return "#%02X%02X%02X" % rgb


def _lch(l, c, h):
    return {"l": round(l, 5), "c": round(c, 5), "h": round(h, 3)}


def ramp(colour):
    rgb = read_colour(colour)
    l0, c0, h0 = srgb_to_oklch(rgb)
    out = []
    for i, name in enumerate(STEPS):
        l = L_TOP - i * (L_TOP - L_BOTTOM) / (len(STEPS) - 1)
        hx, used = colour_at(l, c0, h0)
        out.append({"step": name, "hex": hx, "oklch": _lch(l, used, h0), "chroma_reduced": used < c0 - 0.0009,
                    "on_white": round(contrast.ratio(hx, "#FFFFFF"), 2), "on_black": round(contrast.ratio(hx, "#000000"), 2)})
    closest = min(out, key=lambda s: abs(s["oklch"]["l"] - l0))["step"]
    return {"input": hexof(rgb), "oklch": _lch(l0, c0, h0), "steps": out,
            "reduced_steps": [s["step"] for s in out if s["chroma_reduced"]], "closest_step": closest}


def pair(colour, ground):
    rgb, bg = read_colour(colour), read_colour(ground, "ground colour")
    start, bg_hex = hexof(rgb), hexof(bg)
    l0, c0, h0 = srgb_to_oklch(rgb)
    now = contrast.ratio(start, bg_hex)
    found = {t: {"darker": None, "lighter": None} for t in TARGETS}
    for way, sign in (("darker", -1), ("lighter", 1)):
        open_targets = [t for t in TARGETS if now < t]
        i = 1
        while open_targets and 0 <= l0 + sign * i * NOTCH <= 1:
            l = l0 + sign * i * NOTCH
            hx, used = colour_at(l, c0, h0)
            r = contrast.ratio(hx, bg_hex)
            for t in list(open_targets):
                if r >= t:
                    found[t][way] = {"hex": hx, "oklch": _lch(l, used, h0), "ratio": round(r, 2)}
                    open_targets.remove(t)
            i += 1
    return {"colour": start, "oklch": _lch(l0, c0, h0), "on": bg_hex,
            "targets": [{"target": t, "as_is": {"hex": start, "ratio": round(now, 2), "passes": now >= t},
                         "darker": found[t]["darker"], "lighter": found[t]["lighter"]} for t in TARGETS]}


# --- output ------------------------------------------------------------------------------------------

def _fmt(ch):
    return f"L {ch['l']:.3f}  C {ch['c']:.3f}  H {ch['h']:.1f}"


def print_ramp(d):
    print(f"Ramp of {d['input']}  (OKLCH {_fmt(d['oklch'])}): 11 steps, even in lightness, same hue")
    print(f"{'step':>5}  {'hex':<8}  {'L':>5}  {'C':>5}  {'H':>5}  {'on white':>8}  {'on black':>8}")
    for s in d["steps"]:
        ch = s["oklch"]
        mark = "  <- chroma brought down" if s["chroma_reduced"] else ""
        print(f"{s['step']:>5}  {s['hex']:<8}  {ch['l']:.3f}  {ch['c']:.3f}  {ch['h']:5.1f}  {s['on_white']:>7.2f}:1  {s['on_black']:>7.2f}:1{mark}")
    if d["reduced_steps"]:
        print(f"\nChroma brought down on steps: {', '.join(map(str, d['reduced_steps']))} "
              "(the colour did not fit on screen at that lightness). No channel was clipped, so the hue holds.")
    else:
        print("\nChroma brought down on steps: none. Every step fits on screen at the colour's own chroma.")
    print(f"Step closest to {d['input']}: {d['closest_step']}.")
    print("Contrast is WCAG 2: 4.5 body text, 3 large text and UI parts.")


def print_pair(d):
    print(f"{d['colour']}  (OKLCH {_fmt(d['oklch'])}) on {d['on']}")
    names = {4.5: "4.5:1 (body text)", 3.0: "3:1 (large text, icons, borders)"}
    for t in d["targets"]:
        print(f"\n{names[t['target']]}")
        a = t["as_is"]
        print(f"  as it is: {a['ratio']:.2f}:1  {'passes' if a['passes'] else 'fails'}")
        if a["passes"]:
            continue
        for way in ("darker", "lighter"):
            c = t[way]
            if c is None:
                print(f"  {way}: no {way} colour of this hue reaches {t['target']:g}:1 on {d['on']}")
            else:
                print(f"  {way}: {c['hex']}  (OKLCH {_fmt(c['oklch'])})  {c['ratio']:.2f}:1")
    print("\nNearest means the smallest change of lightness; hue and chroma are kept (chroma lowered only if it must be).")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"palette.py: {message}", file=sys.stderr)
        sys.exit(2)


def main():
    p = Parser(prog="palette.py", description="Even OKLCH steps of a colour, and the nearest step that reaches a contrast.")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ramp", help="11 steps, 50 to 950, even in lightness at the colour's hue")
    a.add_argument("colour")
    b = sub.add_parser("pair", help="nearest colour of the same hue that reaches 4.5:1 and 3:1 on a ground")
    b.add_argument("colour")
    b.add_argument("--on", required=True, metavar="GROUND", help="the background colour")
    for s in (a, b):
        s.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args()
    try:
        d = ramp(args.colour) if args.cmd == "ramp" else pair(args.colour, args.on)
    except ValueError as e:
        print(f"palette.py: {e}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(d, indent=2, ensure_ascii=False))
    else:
        (print_ramp if args.cmd == "ramp" else print_pair)(d)


if __name__ == "__main__":
    main()

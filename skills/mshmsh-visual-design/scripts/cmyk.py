#!/usr/bin/env python3
"""cmyk.py - print colour: what a screen colour will look like on a press, and RGB PDFs made CMYK.

  python cmyk.py colours "#D9A02E" "#1F2A5A" [--paper coated|uncoated] [--json]   CMYK numbers, what they print as, the shift
  python cmyk.py colours "cmyk:60,40,40,100" ...                a CMYK recipe: what it prints as, and its total ink
  python cmyk.py pdf in.pdf out.pdf [--map "#E5471B=0,80,95,0" ...] [--bleed 3]   RGB colours in a PDF -> CMYK;
                                                            --bleed MM also writes TrimBox and BleedBox on every page
  python cmyk.py check a.pdf [b.pdf ...] [--cmyk] [--json]  what colours, images, fonts and boxes a PDF has
  python cmyk.py swatches "#D9A02E" ... [--out proof.svg]   screen colour next to printed estimate

Exit codes: 0 fine, 1 `check --cmyk` found RGB colour, 2 bad input or a PDF it can't change safely.

THE MODEL (small on purpose; the numbers are an ESTIMATE, the printer's proof decides)
  Press data: ISO 12647-2 solid colours for premium coated paper (ICC printing condition PC1),
  CIELAB D50: paper 95/1/-6, C 56/-35/-53, M 48/75/-5, Y 89/-4/92, K 16/0/0, red (M+Y) 48/69/46,
  green (C+Y) 49/-66/24, blue (C+M) 25/21/-47, C+M+Y 23/0/-1. The same page lists the dot gain
  (tone value increase 16% at a 50% tint for C, M and Y; 17.5% for K).
  Forward model (CMYK -> colour): Neugebauer. Dot areas for C, M and Y are combined with the Demichel
  equations over the 8 solid overprints (paper, C, M, Y, MY, CY, CM, CMY); black is a fourth ink laid over
  that. Mixing happens in XYZ raised to 1/n (Yule-Nielsen, n = 2) so light scatter in the paper is
  counted. A small dot-gain curve per ink (fitted once, so the 50% tint comes out near the data above).
  Inverse (colour -> CMYK): a bounded numeric search (compass search, CIE76 distance in Lab) that starts
  from the textbook RGB-to-CMYK formula and adds a small cost for ink, so neutrals come out K-heavy and
  total ink stays at 300% or less. Exact greys use black ink only; pure black is 0 0 0 100; white is
  0 0 0 0.
  Colour maths: sRGB -> XYZ (D65) -> Bradford -> D50, then relative to the paper white (so white is
  the paper), CIELAB. The shift shown is CIEDE2000 between the screen colour and the printed estimate.
  Press data source (public): https://registry.color.org/printing-conditions/pc1

PAPER: coated is the default. `--paper uncoated` uses the ISO 12647-2 aims for printing condition 5 (wood-free
  uncoated; https://registry.color.org/printing-conditions/pc5): its own paper colour 95/1/-4 and duller solids (C 60/-25/-44,
  M 55/60/-2, Y 89/-3/76, K 33/1/1, and the overprints), tone value increase 22% (coated: 16%), total ink 300%, black at
  most 96% (PSO Uncoated v3, FOGRA52: https://registry.color.org/profile-registry/PSOuncoated_v3_FOGRA52). The 300% total-ink
  limit is also used for coated paper.

HOW FAR OFF IT IS (measured, tests/checks/press_fogra.py): 85 CMYK patches (primaries, overprints, grey and tint ramps, rich
  black, 50 mixed) against the ECI PSO Coated v3 (FOGRA51) and PSO Uncoated v3 (FOGRA52) profiles, as CIEDE2000: coated median 1.7,
  95th percentile 4.6; uncoated median 2.5, 95th percentile 5.1. The primaries are within 1 (coated) and 3 (uncoated); a rich
  black is 2 (coated) and 4 (uncoated). Mixes heavy in black and magenta are the worst, up to about 6.

WHAT IT IS NOT: a printer's profile. It does not use ICC profiles, soft-proof images, match spot colours
or Pantone, convert photos (raster images), or do trapping and overprint. Python 3.8+, standard library only.
"""
import argparse, json, math, os, re, sys, zlib

# ------------------------------------------------------------------------------------------------
# Colour maths
# ------------------------------------------------------------------------------------------------
D50 = (0.9642, 1.0, 0.8249)
SRGB_TO_XYZ = ((0.4124564, 0.3575761, 0.1804375), (0.2126729, 0.7151522, 0.0721750), (0.0193339, 0.1191920, 0.9503041))
XYZ_TO_SRGB = ((3.2404542, -1.5371385, -0.4985314), (-0.9692660, 1.8760108, 0.0415560), (0.0556434, -0.2040259, 1.0572252))
BRADFORD_D65_D50 = ((1.0478112, 0.0228866, -0.0501270), (0.0295424, 0.9904844, -0.0170491), (-0.0092345, 0.0150436, 0.7521316))
BRADFORD_D50_D65 = ((0.9555766, -0.0230393, 0.0631636), (-0.0282895, 1.0099416, 0.0210077), (0.0122982, -0.0204830, 1.3299098))


def mul(m, v):
    return (m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
            m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
            m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2])


def lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def unlin(v):
    v = max(0.0, min(1.0, v))
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def lab_f(t):
    return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116


def lab_finv(t):
    return t ** 3 if t ** 3 > 216 / 24389 else (116 * t - 16) / (24389 / 27)


def rel_to_lab(rel):
    """Paper-relative XYZ (white = 1,1,1) -> CIELAB. The paper is the white of the print."""
    fx, fy, fz = lab_f(max(rel[0], 0.0)), lab_f(max(rel[1], 0.0)), lab_f(max(rel[2], 0.0))
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def lab_to_rel_xyz_d50(L, a, b):
    fy = (L + 16) / 116
    return (D50[0] * lab_finv(fy + a / 500), D50[1] * lab_finv(fy), D50[2] * lab_finv(fy - b / 200))


def rgb_to_rel(rgb):
    """sRGB 0..255 -> paper-relative XYZ: D65 -> Bradford -> D50 -> divided by the D50 white."""
    x = mul(BRADFORD_D65_D50, mul(SRGB_TO_XYZ, [lin(v / 255.0) for v in rgb]))
    return (x[0] / D50[0], x[1] / D50[1], x[2] / D50[2])


def rel_to_rgb(rel):
    x = mul(BRADFORD_D50_D65, (rel[0] * D50[0], rel[1] * D50[1], rel[2] * D50[2]))
    return tuple(int(round(unlin(v) * 255)) for v in mul(XYZ_TO_SRGB, x))


def de2000(l1, l2):
    L1, a1, b1 = l1
    L2, a2, b2 = l2
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    cb = (c1 + c2) / 2
    g = 0.5 * (1 - math.sqrt(cb ** 7 / (cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p, c2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1 = math.degrees(math.atan2(b1, a1p)) % 360 if c1p else 0.0
    h2 = math.degrees(math.atan2(b2, a2p)) % 360 if c2p else 0.0
    dl, dc = L2 - L1, c2p - c1p
    if c1p * c2p == 0:
        dh = 0.0
    else:
        dh = h2 - h1
        dh = dh - 360 if dh > 180 else dh + 360 if dh < -180 else dh
    dH = 2 * math.sqrt(c1p * c2p) * math.sin(math.radians(dh / 2))
    lb, cbp = (L1 + L2) / 2, (c1p + c2p) / 2
    if c1p * c2p == 0:
        hb = h1 + h2
    elif abs(h1 - h2) <= 180:
        hb = (h1 + h2) / 2
    else:
        hb = (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
    t = (1 - 0.17 * math.cos(math.radians(hb - 30)) + 0.24 * math.cos(math.radians(2 * hb))
         + 0.32 * math.cos(math.radians(3 * hb + 6)) - 0.20 * math.cos(math.radians(4 * hb - 63)))
    sl = 1 + 0.015 * (lb - 50) ** 2 / math.sqrt(20 + (lb - 50) ** 2)
    sc, sh = 1 + 0.045 * cbp, 1 + 0.015 * cbp * t
    rt = (-2 * math.sqrt(cbp ** 7 / (cbp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-(((hb - 275) / 25) ** 2)))))
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dH / sh) ** 2 + rt * (dc / sc) * (dH / sh))


# ------------------------------------------------------------------------------------------------
# Press model (forward: CMYK -> colour)
# ------------------------------------------------------------------------------------------------
YN = 2.0                       # Yule-Nielsen n


def _solid(lab, paper):
    x, w = lab_to_rel_xyz_d50(*lab), lab_to_rel_xyz_d50(*paper)
    return tuple((x[i] / w[i]) ** (1 / YN) for i in range(3))   # relative to paper, already at power 1/n


# Per paper: the paper colour and the ink aims (CIELAB D50, ISO 12647-2, public registry), the gain curve (fitted so a
# 50% tint gains 16% coated, 22% uncoated, by Murray-Davies on the dominant channel), the black limit and the total ink
# limit. Solids are C, M, Y, M+Y (red), C+Y (green), C+M (blue), C+M+Y, then K. Coated is printing condition 1
# (https://registry.color.org/printing-conditions/pc1), uncoated is printing condition 5 (.../pc5).
PAPERS = {"coated": {"gain": (0.065, 0.065, 0.03), "kmax": 1.0, "tac": 300, "paper": (95, 1, -6),
                     "solids": ((56, -35, -53), (48, 75, -5), (89, -4, 92), (48, 69, 46), (49, -66, 24), (25, 21, -47),
                                (23, 0, -1)), "black": (16, 0, 0)},
          "uncoated": {"gain": (0.13, 0.13, 0.095), "kmax": 0.96, "tac": 300, "paper": (95, 1, -4),
                       "solids": ((60, -25, -44), (55, 60, -2), (89, -3, 76), (53, 56, 27), (53, -43, 14), (39, 9, -30),
                                  (35, 0, -3)), "black": (33, 1, 1)}}
GAIN = KMAX = TAC = _paper = _P = _K = _PAPER = None


def use_paper(name):
    """Switch the model to a paper; the colour cache is per paper."""
    global GAIN, KMAX, TAC, _paper, _P, _K, _PAPER
    p = PAPERS[name]
    GAIN, KMAX, TAC, _paper = p["gain"], p["kmax"], p["tac"], name
    _P = [(1.0, 1.0, 1.0)] + [_solid(lab, p["paper"]) for lab in p["solids"]]   # paper, C, M, Y, MY, CY, CM, CMY
    _K = _solid(p["black"], p["paper"])
    _PAPER = lab_to_rel_xyz_d50(*p["paper"])


use_paper("coated")


def tone_gain_at_50(name):
    """How much a 50% cyan tint grows on this paper, in percent (Murray-Davies on the red-absorbing channel)."""
    old = _paper
    use_paper(name)
    try:
        solid, tint = press_rel(1.0, 0, 0, 0)[0], press_rel(0.5, 0, 0, 0)[0]
        return round(((1.0 - tint) / (1.0 - solid) - 0.5) * 100, 1)
    finally:
        use_paper(old)


def press_rel(c, m, y, k):
    """CMYK 0..1 -> paper-relative XYZ the press shows."""
    k = min(k, KMAX)
    c += 4 * GAIN[0] * c * (1 - c)
    m += 4 * GAIN[1] * m * (1 - m)
    y += 4 * GAIN[2] * y * (1 - y)
    w = ((1 - c) * (1 - m) * (1 - y), c * (1 - m) * (1 - y), (1 - c) * m * (1 - y), (1 - c) * (1 - m) * y,
         (1 - c) * m * y, c * (1 - m) * y, c * m * (1 - y), c * m * y)
    out = []
    for i in range(3):
        s = 0.0
        for j in range(8):
            s += w[j] * _P[j][i]
        out.append(((1 - k) * s + k * _K[i]) ** YN)
    return tuple(out)


def press_lab(cmyk):
    return rel_to_lab(press_rel(*cmyk))


# ------------------------------------------------------------------------------------------------
# Inverse: RGB -> CMYK
# ------------------------------------------------------------------------------------------------
INK_COST = 1.0                 # one Lab unit per 100% of ink: keeps the mix lean and neutrals K-heavy
MAX_INK = 3.0                  # kept equal to TAC / 100
KP_WEIGHT = 30.0


def ink_wanted(rgb):
    """Total ink (percent) this screen colour would use if the paper had no limit: more than the paper's limit
    means the printed colour will be lighter or duller than the screen."""
    global MAX_INK
    old, MAX_INK = MAX_INK, 4.0
    try:
        kp = max(0.0, 1 - 1.1 * max(rgb) / 255.0)
        x = _search((rel_to_lab(rgb_to_rel(rgb)), kp), _textbook(rgb))
    finally:
        MAX_INK = old
    return int(round(sum(x) * 100))


def _cost(x, target):
    """Lab distance + ink cost + a pull towards light black generation (kp) so bright colours stay K-light."""
    L, a, b = press_lab(x)
    d = math.sqrt((L - target[0][0]) ** 2 + (a - target[0][1]) ** 2 + (b - target[0][2]) ** 2)
    ink = x[0] + x[1] + x[2] + x[3]
    return d + INK_COST * ink + KP_WEIGHT * (x[3] - target[1]) ** 2 + (60.0 * (ink - MAX_INK) if ink > MAX_INK else 0.0)


def _textbook(rgb):
    r, g, b = [v / 255.0 for v in rgb]
    k = 1 - max(r, g, b)
    if k >= 1:
        return [0.0, 0.0, 0.0, 1.0]
    return [(1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k]


def _search(target, start):
    x = [min(1.0, max(0.0, v)) for v in start]
    best = _cost(x, target)
    step = 0.2
    dirs = []
    for i in range(4):
        for s in (1, -1):
            d = [0, 0, 0, 0]
            d[i] = s
            dirs.append(d)
    for i in range(4):
        for j in range(i + 1, 4):
            for si in (1, -1):
                for sj in (1, -1):
                    d = [0, 0, 0, 0]
                    d[i], d[j] = si, sj
                    dirs.append(d)
    while step > 0.0015:
        improved = False
        for d in dirs:
            y = [min(1.0, max(0.0, x[i] + d[i] * step)) for i in range(4)]
            cy = _cost(y, target)
            if cy < best - 1e-9:
                x, best, improved = y, cy, True
        if not improved:
            step /= 2
    return x


def _grey_k(rgb):
    """Exact grey: black ink only. Find the K that gives the same lightness as the screen grey."""
    target = rel_to_lab(rgb_to_rel(rgb))[0]
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if press_lab((0, 0, 0, mid))[0] > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


_cache = {}


def rgb_to_cmyk(rgb):
    """sRGB (r, g, b) 0..255 -> whole-percent [C, M, Y, K] for a coated-paper press."""
    rgb = tuple(rgb)
    if (_paper, rgb) in _cache:
        return list(_cache[(_paper, rgb)])
    if rgb == (255, 255, 255):
        out = [0, 0, 0, 0]
    elif rgb == (0, 0, 0):
        out = [0, 0, 0, 100]
    elif rgb[0] == rgb[1] == rgb[2]:
        out = [0, 0, 0, int(round(_grey_k(rgb) * 100))]
    else:
        kp = max(0.0, 1 - 1.1 * max(rgb) / 255.0)
        x = _search((rel_to_lab(rgb_to_rel(rgb)), kp), _textbook(rgb))
        out = [int(round(v * 100)) for v in x]
        while sum(out) > TAC:                       # rounding can tip it over by a point
            i = max(range(3), key=lambda j: out[j])
            out[i] -= 1
    _cache[(_paper, rgb)] = tuple(out)
    return out


def prints_as(cmyk):
    return rel_to_rgb(press_rel(*[v / 100.0 for v in cmyk]))


def shift_of(rgb, cmyk):
    return de2000(rel_to_lab(rgb_to_rel(rgb)), press_lab([v / 100.0 for v in cmyk]))


def shift_word(de):
    return "close" if de < 5 else "noticeable" if de < 12 else "big"


SHIFT_TEXT = {"close": "you will hardly see a difference",
              "noticeable": "a little duller or darker on paper; look at it on the proof",
              "big": "the screen colour cannot be printed"}
LAST_LINE = ("These numbers are an estimate for a typical coated-paper press (a model, not your printer's profile); "
             "the printer's proof decides.")
BIG_DARK = ("a big dark area (a poster ground, a dark panel) in K alone prints as a flat dark grey: use the "
            "printer's rich black there (often C60 M40 Y40 K100; ask for theirs)")


def hexs(rgb):
    return "#%02X%02X%02X" % tuple(rgb)


def parse_hex(text):
    t = text.strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{3}", t):
        t = "".join(ch * 2 for ch in t)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", t):
        raise ValueError("%s is not a colour. Write it like #D9A02E (or D9A02E, or #FA0)." % text)
    return tuple(int(t[i:i + 2], 16) for i in (0, 2, 4))


CMYK_IN = re.compile(r"cmyk:\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*", re.I)
PAPER_LINE = {
    "coated": "Paper: coated paper (premium coated, the usual press model). For uncoated stock add --paper uncoated.",
    "uncoated": ("Paper: uncoated. Uncoated prints duller and darker than coated. The model counts what PSO Uncoated v3 gives "
                 "(its duller solid colours, dot gain 22%, total ink at most 300%, black at most 96%); measured against the press "
                 "profile, the estimate is a median 2.5 units (CIEDE2000) away."),
}


def ink_note(total, wanted=None):
    """Plain words when the colour needs more ink than the paper takes, or None."""
    if total > TAC:
        return "total ink %d%% is more than the %d%% this paper takes: ink piles up, dries badly and can offset. Keep it at %d%% or less." % (total, TAC, TAC)
    if wanted and wanted > TAC:
        return ("to match the screen this colour would need about %d%% ink, and the paper takes %d%%: it will print lighter or duller "
                "than the screen" % (wanted, TAC))
    return None


def describe(text):
    m = CMYK_IN.fullmatch(text.strip())
    if m:
        vals = [float(v) for v in m.groups()]
        if any(v > 100 for v in vals):
            raise ValueError("%s: the four numbers are percents, 0 to 100." % text)
        pr = rel_to_rgb(press_rel(*[v / 100.0 for v in vals]))
        total = int(round(sum(vals)))
        note = ink_note(total)
        if vals[3] > KMAX * 100 + 1e-9:
            extra = "black above %d%% is not taken on this paper: it prints as %d%%" % (KMAX * 100, KMAX * 100)
            note = extra if not note else note.rstrip(".") + ". Also, " + extra
        return {"input": "cmyk:" + ",".join("%g" % v for v in vals), "cmyk": [int(v) if v == int(v) else v for v in vals],
                "prints_as": hexs(pr), "shift": None, "shift_word": None, "total_ink": total, "use_on_screen": None, "ink_note": note}
    if text.strip().lower().startswith("cmyk"):
        raise ValueError("%s is not a CMYK recipe. Write it like cmyk:C,M,Y,K with four percents, for example cmyk:60,40,40,100." % text)
    rgb = parse_hex(text)
    cmyk = rgb_to_cmyk(rgb)
    pr = prints_as(cmyk)
    de = shift_of(rgb, cmyk)
    word = shift_word(de)
    black = rgb == (0, 0, 0)
    return {"input": hexs(rgb), "cmyk": cmyk, "prints_as": hexs(pr), "shift": round(de, 1), "shift_word": word,
            "total_ink": sum(cmyk), "use_on_screen": hexs(pr) if word == "big" else None,
            "ink_note": None if black or rgb[0] == rgb[1] == rgb[2] else ink_note(sum(cmyk), ink_wanted(rgb))}


def last_line():
    return LAST_LINE if _paper == "coated" else LAST_LINE.replace("a typical coated-paper press", "uncoated paper")


def cmd_colours(a):
    use_paper(a.paper)
    try:
        items = [describe(h) for h in a.colours]
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"paper": a.paper, "paper_note": PAPER_LINE[a.paper], "colours": items, "note": last_line()}, indent=1))
        return 0
    print(PAPER_LINE[a.paper])
    for x in items:
        c = x["cmyk"]
        print("%s  ->  CMYK %s %s %s %s    total ink %d%%%s" % (x["input"], c[0], c[1], c[2], c[3], x["total_ink"],
                                                              "" if x["total_ink"] <= TAC else "  (too much: keep it at %d or less)" % TAC))
        if x["shift"] is None:
            print("    prints as %s" % x["prints_as"])
        else:
            print("    prints as %s    shift: %s (dE %.1f): %s" % (x["prints_as"], x["shift_word"], x["shift"], SHIFT_TEXT[x["shift_word"]]))
        if x.get("ink_note"):
            print("    Warning: " + x["ink_note"])
        if x["use_on_screen"]:
            print("    use %s on screen too, so the client approves what will print" % x["use_on_screen"])
        if c == [0, 0, 0, 100] and x["shift"] is not None:
            print("    black text and thin lines are K only: never build them from four inks")
            print("    " + BIG_DARK)
            if KMAX < 1:
                print("    on this paper black ink tops out at %d%%: a solid black area prints as %d%% K, not full black" % (KMAX * 100, KMAX * 100))
        if c == [0, 0, 0, 0]:
            print("    white is no ink: the paper")
    print(last_line())
    return 0


def cmd_swatches(a):
    use_paper(a.paper)
    try:
        items = [describe(h) for h in a.colours]
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    w, h = 220, 230
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="sans-serif">'
             % (w * len(items), h + 40, w * len(items), h + 40), '<rect width="100%" height="100%" fill="#FFFFFF"/>']
    for i, x in enumerate(items):
        ox = i * w
        c = x["cmyk"]
        parts += ['<rect x="%d" y="10" width="95" height="120" fill="%s"/>' % (ox + 10, x["input"]),
                  '<rect x="%d" y="10" width="95" height="120" fill="%s"/>' % (ox + 110, x["prints_as"]),
                  '<text x="%d" y="148" font-size="11" fill="#444444">screen</text>' % (ox + 10),
                  '<text x="%d" y="148" font-size="11" fill="#444444">printed estimate</text>' % (ox + 110),
                  '<text x="%d" y="168" font-size="14" fill="#111111">%s</text>' % (ox + 10, x["input"]),
                  '<text x="%d" y="188" font-size="13" fill="#111111">CMYK %d %d %d %d</text>' % (ox + 10, c[0], c[1], c[2], c[3]),
                  '<text x="%d" y="208" font-size="12" fill="#111111">shift: %s (dE %.1f)</text>' % (ox + 10, x["shift_word"], x["shift"])]
        if x["use_on_screen"]:
            parts.append('<text x="%d" y="226" font-size="12" fill="#B00020">use %s on screen too</text>' % (ox + 10, x["use_on_screen"]))
    foot = ("An estimate for a typical coated-paper press; the printer\'s proof decides." if a.paper == "coated"
            else "An estimate for uncoated paper (it prints duller than coated); the printer\'s proof decides.")
    parts += ['<text x="10" y="%d" font-size="11" fill="#444444">%s</text>' % (h + 30, foot), "</svg>"]
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts) + "\n")
    print("Wrote %s (%d swatches)" % (a.out, len(items)))
    print(last_line())
    return 0


# ------------------------------------------------------------------------------------------------
# A small PDF reader/writer: just enough for what Chrome and WeasyPrint write (classic xref table).
# Anything else (compressed xref, object streams, encryption, incremental updates) is refused.
# ------------------------------------------------------------------------------------------------
class Unsupported(Exception):
    pass


class Name(str):
    pass


class Ref(object):
    def __init__(self, num, gen):
        self.num, self.gen = num, gen


WS = b"\x00\t\n\x0c\r "
DELIM = b"()<>[]{}/%"
NUMBER = re.compile(rb"[+-]?(?:\d+\.?\d*|\.\d+)$")
REF = re.compile(rb"(\d+)\s+(\d+)\s+R(?![\w])")
NUM_AT = re.compile(rb"[+-]?(?:\d+\.?\d*|\.\d+)")
WORD = re.compile(rb"[A-Za-z]+")
LEN_KEY = re.compile(r"/Length\s+\d+(?:\s+\d+\s+R)?")
GROUP_CS = re.compile(r"/CS\s*/DeviceRGB")


def skip_ws(b, i):
    n = len(b)
    while i < n:
        if b[i] in WS:
            i += 1
        elif b[i] == 37:
            while i < n and b[i] not in b"\r\n":
                i += 1
        else:
            break
    return i


def parse_value(b, i):
    i = skip_ws(b, i)
    if i >= len(b):
        raise Unsupported("the file stops in the middle of an object")
    c = b[i]
    if b[i:i + 2] == b"<<":
        d, i = {}, i + 2
        while True:
            i = skip_ws(b, i)
            if b[i:i + 2] == b">>":
                return d, i + 2
            k, i = parse_value(b, i)
            if not isinstance(k, Name):
                raise Unsupported("a dictionary in the file is damaged")
            d[str(k)], i = parse_value(b, i)
    if c == 91:
        lst, i = [], i + 1
        while True:
            i = skip_ws(b, i)
            if b[i:i + 1] == b"]":
                return lst, i + 1
            v, i = parse_value(b, i)
            lst.append(v)
    if c == 47:
        j = i + 1
        while j < len(b) and b[j] not in WS and b[j] not in DELIM:
            j += 1
        raw = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), b[i + 1:j])
        return Name(raw.decode("latin-1")), j
    if c == 40:
        j, depth = i + 1, 1
        while j < len(b) and depth:
            if b[j] == 92:
                j += 1
            elif b[j] == 40:
                depth += 1
            elif b[j] == 41:
                depth -= 1
            j += 1
        return b[i:j], j
    if c == 60:
        j = b.index(b">", i)
        return b[i:j + 1], j + 1
    m = REF.match(b, i)
    if m:
        return Ref(int(m.group(1)), int(m.group(2))), m.end()
    m = NUM_AT.match(b, i)
    if m:
        t = m.group(0)
        return (float(t) if b"." in t else int(t)), m.end()
    m = WORD.match(b, i)
    if m:
        return {b"true": True, b"false": False, b"null": None}.get(m.group(0), m.group(0)), m.end()
    raise Unsupported("something in the file is not readable")


class Obj(object):
    pass


class Doc(object):
    """One classic-xref PDF, read whole into memory."""

    def __init__(self, data):
        self.data = data
        if not data.startswith(b"%PDF-"):
            raise Unsupported("this is not a PDF file")
        k = data.rfind(b"startxref")
        m = re.compile(rb"startxref\s+(\d+)").match(data, k) if k >= 0 else None
        if not m:
            raise Unsupported("it has no cross-reference table at the end")
        off = int(m.group(1))
        if data[off:off + 4] != b"xref":
            raise Unsupported("it uses a compressed cross-reference (a PDF 1.5 feature)")
        i = off + 4
        entries = {}
        while True:
            i = skip_ws(data, i)
            if data[i:i + 7] == b"trailer":
                break
            h = re.compile(rb"(\d+)\s+(\d+)").match(data, i)
            if not h:
                raise Unsupported("its cross-reference table is damaged")
            first, count = int(h.group(1)), int(h.group(2))
            i = h.end()
            for n in range(count):
                e = re.compile(rb"\s*(\d{10})\s(\d{5})\s([nf])").match(data, i)
                if not e:
                    raise Unsupported("its cross-reference table is damaged")
                if e.group(3) == b"n":
                    entries[first + n] = (int(e.group(1)), int(e.group(2)))
                i = e.end()
        tstart = skip_ws(data, i + 7)
        self.trailer, tend = parse_value(data, tstart)
        self.trailer_raw = data[tstart:tend]
        if not isinstance(self.trailer, dict):
            raise Unsupported("its trailer is damaged")
        if "Encrypt" in self.trailer:
            raise Unsupported("it is protected with a password (encrypted)")
        if "Prev" in self.trailer or "XRefStm" in self.trailer:
            raise Unsupported("it was saved in several steps (incremental updates)")
        self.size = int(self.trailer.get("Size", 0))
        self.objs = {}
        self.lengths = entries
        for num, (o, gen) in sorted(entries.items()):
            self.objs[num] = self._read_obj(num, gen, o)
        self.first_offset = min([e[0] for e in entries.values()] or [len(data)])

    def _read_obj(self, num, gen, o):
        b = self.data
        m = re.compile(rb"%d\s+%d\s+obj\b" % (num, gen)).match(b, o)
        if not m:
            raise Unsupported("its cross-reference table does not match its objects")
        ob = Obj()
        ob.num, ob.gen, ob.start = num, gen, o
        ob.vstart = skip_ws(b, m.end())
        ob.value, ob.vend = parse_value(b, ob.vstart)
        ob.sstart = ob.send = None
        j = skip_ws(b, ob.vend)
        if isinstance(ob.value, dict) and str(ob.value.get("Type", "")) in ("ObjStm", "XRef"):
            raise Unsupported("it keeps objects in compressed object streams (a PDF 1.5 feature)")
        if b[j:j + 6] == b"stream":
            j += 6
            j += 2 if b[j:j + 2] == b"\r\n" else 1
            ln = ob.value.get("Length") if isinstance(ob.value, dict) else None
            if isinstance(ln, Ref):
                ln = self._peek_int(ln)
            if not isinstance(ln, int) or not re.match(rb"\s*endstream", b[j + ln:j + ln + 12]):
                raise Unsupported("a stream's length is not what the file says")
            ob.sstart, ob.send = j, j + ln
            j = skip_ws(b, ob.send) + len(b"endstream")
        e = re.compile(rb"\s*endobj").match(b, j)
        if not e:
            raise Unsupported("an object does not end where expected")
        ob.end = e.end()
        return ob

    def _peek_int(self, ref):
        """A stream's /Length can be a reference to a number object further on in the file."""
        off = self.lengths.get(ref.num)
        if not off:
            return None
        m = re.compile(rb"%d\s+%d\s+obj\s*" % (ref.num, ref.gen)).match(self.data, off[0])
        return parse_value(self.data, m.end())[0] if m else None

    def resolve(self, v):
        seen = 0
        while isinstance(v, Ref) and seen < 20:
            o = self.objs.get(v.num)
            v = o.value if o else None
            seen += 1
        return v

    def stream_bytes(self, ob):
        """Decoded stream: none or FlateDecode only; anything else is refused."""
        raw = self.data[ob.sstart:ob.send]
        d = ob.value
        f = self.resolve(d.get("Filter"))
        if f is None:
            return raw
        if isinstance(f, list) and len(f) == 1:
            f = self.resolve(f[0])
        if f != "FlateDecode" or d.get("DecodeParms") is not None or d.get("DP") is not None:
            raise Unsupported("object %d uses a stream encoding this tool cannot read (%s)" % (ob.num, f))
        try:
            return zlib.decompress(raw)
        except zlib.error:
            raise Unsupported("object %d has a damaged compressed stream" % ob.num)

    def pages(self):
        out, seen = [], set()

        def walk(v, depth=0):
            v2 = self.resolve(v)
            if not isinstance(v2, dict) or id(v2) in seen or depth > 40:
                return
            seen.add(id(v2))
            if "Kids" not in v2:
                out.append(v2)
            for kid in self.resolve(v2.get("Kids")) or []:
                walk(kid, depth + 1)
        root = self.resolve(self.trailer.get("Root"))
        if isinstance(root, dict):
            walk(root.get("Pages"))
        if not out:                                  # a page tree we could not walk: take every page object
            out = [o.value for o in self.objs.values() if isinstance(o.value, dict) and str(o.value.get("Type", "")) == "Page"]
        return out

    def inherited(self, d, key):
        for _ in range(40):
            if not isinstance(d, dict):
                return None
            if key in d:
                return self.resolve(d[key])
            d = self.resolve(d.get("Parent"))
        return None


def space_class(doc, v):
    v = doc.resolve(v)
    if isinstance(v, Name):
        return {"DeviceRGB": "rgb", "DeviceCMYK": "cmyk", "DeviceGray": "gray", "Pattern": "pattern"}.get(str(v), "other")
    if isinstance(v, list) and v:
        head = str(doc.resolve(v[0]))
        if head == "ICCBased" and len(v) > 1:
            d = doc.resolve(v[1])
            n = d.get("N") if isinstance(d, dict) else None
            return {3: "icc3", 4: "cmyk", 1: "gray"}.get(n, "other")
        if head == "CalRGB":
            return "icc3"
        if head == "CalGray":
            return "gray"
        if head == "Pattern":
            return "pattern"
    return "other"


def spaces_of(doc, res):
    res = doc.resolve(res)
    cs = doc.resolve(res.get("ColorSpace")) if isinstance(res, dict) else None
    return {k: space_class(doc, v) for k, v in cs.items()} if isinstance(cs, dict) else {}


# ------------------------------------------------------------------------------------------------
# Content streams
# ------------------------------------------------------------------------------------------------
def new_stats():
    return {"rgb": 0, "cmyk": 0, "gray": 0, "other_rgb": 0, "shadings": 0, "inline_images": 0}


def new_state():
    return {"fill": "gray", "stroke": "gray", "stack": []}


def fnum(v):
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def rgb8(v):
    return tuple(max(0, min(255, int(round(x * 255)))) for x in v)


def scan(data, spaces, state, conv, stats):
    """Walk one content stream and count its colour commands. With conv(r, g, b) -> [c, m, y, k] (0..1) the
    RGB colours are rewritten and the new stream is returned (otherwise None).
    state = colour space of the fill and the stroke, plus the q/Q stack; it carries over between pieces of a page."""
    n, i = len(data), 0
    pieces, last, ops = [], 0, []

    def put(s, e, text):
        nonlocal last
        pieces.append(data[last:s])
        pieces.append(text)
        last = e

    def nums(k):
        if len(ops) >= k and all(o[0] == "num" for o in ops[-k:]):
            return [float(data[s:e]) for kind, s, e in ops[-k:]]
        return None

    while i < n:
        c = data[i]
        if c in WS:
            i += 1
            continue
        if c == 37:
            while i < n and data[i] not in b"\r\n":
                i += 1
            continue
        s = i
        if c == 40:
            depth = 1
            i += 1
            while i < n and depth:
                ch = data[i]
                if ch == 92:
                    i += 1
                elif ch == 40:
                    depth += 1
                elif ch == 41:
                    depth -= 1
                i += 1
            ops.append(("str", s, i))
            continue
        if c == 60:
            if data[i:i + 2] == b"<<":
                i += 2
            else:
                j = data.find(b">", i)
                i = n if j < 0 else j + 1
            ops.append(("other", s, i))
            continue
        if c in b">[]{})":
            i += 2 if data[i:i + 2] == b">>" else 1
            ops.append(("other", s, i))
            continue
        if c == 47:
            i += 1
            while i < n and data[i] not in WS and data[i] not in DELIM:
                i += 1
            ops.append(("name", s, i))
            continue
        while i < n and data[i] not in WS and data[i] not in DELIM:
            i += 1
        tok = data[s:i]
        if NUMBER.match(tok):
            ops.append(("num", s, i))
            continue
        if tok in (b"rg", b"RG"):
            v = nums(3)
            side = "fill" if tok == b"rg" else "stroke"
            if v is not None:
                stats["rgb"] += 1
                if conv:
                    put(ops[-3][1], i, (" ".join(fnum(x) for x in conv(*rgb8(v))) + (" k" if tok == b"rg" else " K")).encode())
                    state[side] = "cmyk"
                else:
                    state[side] = "rgb"
        elif tok in (b"k", b"K"):
            stats["cmyk"] += 1
            state["fill" if tok == b"k" else "stroke"] = "cmyk"
        elif tok in (b"g", b"G"):
            stats["gray"] += 1
            state["fill" if tok == b"g" else "stroke"] = "gray"
        elif tok in (b"cs", b"CS") and ops and ops[-1][0] == "name":
            nm = data[ops[-1][1] + 1:ops[-1][2]].decode("latin-1")
            cls = {"DeviceRGB": "rgb", "DeviceCMYK": "cmyk", "DeviceGray": "gray"}.get(nm) or spaces.get(nm, "other")
            if cls == "rgb" and conv:
                put(ops[-1][1], i, b"/DeviceCMYK " + tok)
                cls = "rgbc"                      # was RGB, now CMYK: its sc/scn numbers still have to change
            state["fill" if tok == b"cs" else "stroke"] = cls
        elif tok in (b"sc", b"scn", b"SC", b"SCN"):
            side = "fill" if tok in (b"sc", b"scn") else "stroke"
            cls = state[side]
            if cls in ("rgb", "rgbc") and nums(3) is not None:
                stats["rgb"] += 1
                if cls == "rgbc":
                    put(ops[-3][1], ops[-1][2], " ".join(fnum(x) for x in conv(*rgb8(nums(3)))).encode())
            elif cls == "cmyk" and (nums(4) is not None):
                stats["cmyk"] += 1
            elif cls == "gray" and nums(1) is not None:
                stats["gray"] += 1
            elif cls == "icc3":
                stats["other_rgb"] += 1
        elif tok == b"q":
            state["stack"].append((state["fill"], state["stroke"]))
        elif tok == b"Q":
            if state["stack"]:
                state["fill"], state["stroke"] = state["stack"].pop()
        elif tok == b"sh":
            stats["shadings"] += 1
        elif tok == b"BI":
            stats["inline_images"] += 1
            m = re.compile(rb"\sID\s").search(data, i)
            if m:
                e = re.compile(rb"\sEI(?=\s|$)").search(data, m.end())
                i = e.end() if e else n
        ops = []
    if not conv:
        return None
    pieces.append(data[last:])
    return b"".join(pieces)


# ------------------------------------------------------------------------------------------------
# The pdf command
# ------------------------------------------------------------------------------------------------
HOW_ELSE = ("Nothing was written. Export the PDF again from Chrome (node scripts/shoot.mjs page.html out --pdf), "
            "or ask the printer to convert it to CMYK.")


def content_jobs(doc):
    """Streams that hold page content (pages, form XObjects, tiling patterns); a page's pieces share colour state."""
    jobs, done = [], set()
    for page in doc.pages():
        spaces = spaces_of(doc, doc.inherited(page, "Resources"))
        c = doc.resolve(page.get("Contents"))
        refs = c if isinstance(c, list) else [page.get("Contents")]
        state = new_state()
        for r in refs:
            if isinstance(r, Ref) and r.num in doc.objs and doc.objs[r.num].sstart is not None and r.num not in done:
                done.add(r.num)
                jobs.append((doc.objs[r.num], spaces, state))
    for ob in doc.objs.values():
        v = ob.value
        if ob.sstart is not None and ob.num not in done and isinstance(v, dict) and \
                (str(v.get("Subtype", "")) == "Form" or v.get("PatternType") == 1):
            done.add(ob.num)
            jobs.append((ob, spaces_of(doc, v.get("Resources")), new_state()))
    return jobs


def image_spaces(doc):
    out = {}
    for ob in doc.objs.values():
        v = ob.value
        if ob.sstart is not None and isinstance(v, dict) and str(v.get("Subtype", "")) == "Image":
            if v.get("ImageMask") is True:
                name = "mask (1-bit)"
            else:
                cs = doc.resolve(v.get("ColorSpace"))
                name = str(cs) if isinstance(cs, Name) else str(doc.resolve(cs[0])) if isinstance(cs, list) and cs else "unknown"
            out[name] = out.get(name, 0) + 1
    return out


def count_shadings(doc, stats):
    return stats["shadings"] + sum(1 for o in doc.objs.values() if isinstance(o.value, dict) and "ShadingType" in o.value)


def parse_maps(items):
    maps = {}
    for it in items or []:
        m = re.fullmatch(r"\s*(#?[0-9a-fA-F]{3,6})\s*=\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*", it)
        if not m:
            raise ValueError('--map %s is not in the form "#E5471B=0,80,95,0" (the colour, then C,M,Y,K in percent).' % it)
        vals = [float(m.group(i)) for i in range(2, 6)]
        if any(v > 100 for v in vals):
            raise ValueError("--map %s: the four numbers are percents, 0 to 100." % it)
        maps[parse_hex(m.group(1))] = [v / 100.0 for v in vals]
    return maps


BOX_KEYS = re.compile(r"/(?:TrimBox|BleedBox)\s*\[[^\]]*\]\s*")


def media_pt(doc, page):
    """[x0, y0, x1, y1] of the page's MediaBox in points (it may come from the page tree), or None."""
    v = doc.inherited(page, "MediaBox")
    try:
        x0, y0, x1, y1 = [float(doc.resolve(t)) for t in v]
    except (TypeError, ValueError):
        return None
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]


def box_patches(doc, bleed_mm):
    """{object number: text editor} that sets TrimBox (the page less the bleed on each side) and BleedBox
    (the whole page: the artwork runs to the page edge) on every page. Raises ValueError with a plain reason."""
    b = bleed_mm * 72.0 / 25.4
    patches, sizes = {}, []
    owner = {id(o.value): n for n, o in doc.objs.items() if isinstance(o.value, dict)}
    for page in doc.pages():
        m = media_pt(doc, page)
        num = owner.get(id(page))
        if m is None or num is None:
            raise ValueError("a page has no size (MediaBox) it can read")
        if 2 * b >= min(m[2] - m[0], m[3] - m[1]):
            raise ValueError("%g mm of bleed is more than half of a page (%.1f x %.1f mm): the trim would be empty. "
                             "Give the bleed in millimetres, usually 3." % (bleed_mm, (m[2] - m[0]) * 25.4 / 72, (m[3] - m[1]) * 25.4 / 72))
        trim = [m[0] + b, m[1] + b, m[2] - b, m[3] - b]
        add = " /TrimBox [%s] /BleedBox [%s] " % (" ".join("%.3f" % v for v in trim), " ".join("%.3f" % v for v in m))

        def edit(text, add=add):
            t = BOX_KEYS.sub("", text).rstrip()
            if not t.endswith(">>"):
                raise ValueError("a page dictionary is not what this tool expects")
            return t[:-2].rstrip() + add + ">>"
        patches[num] = edit
        sizes.append((trim[2] - trim[0], trim[3] - trim[1]))
    return patches, sizes


def percent_text(frac):
    v = round(frac * 100, 1)
    return str(int(v)) if v == int(v) else str(v)


def cmd_pdf(a):
    try:
        maps = parse_maps(a.map)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    bleed = None
    if a.bleed is not None:
        try:
            bleed = float(a.bleed)
            if not 0 < bleed < 1000:
                raise ValueError
        except ValueError:
            print("--bleed is the bleed in millimetres, more than 0 (usually 3). You wrote '%s'." % a.bleed, file=sys.stderr)
            return 2
    if not os.path.isfile(a.input):
        print("I can't find %s. Check the path." % a.input, file=sys.stderr)
        return 2
    if os.path.abspath(a.output) == os.path.abspath(a.input) or (os.path.exists(a.output) and os.path.samefile(a.output, a.input)):
        print("The output must be a new file: this tool never overwrites its input. Pick another name.", file=sys.stderr)
        return 2
    with open(a.input, "rb") as f:
        data = f.read()
    used = {}

    def conv(r, g, b):
        used[(r, g, b)] = used.get((r, g, b), 0) + 1
        return maps[(r, g, b)] if (r, g, b) in maps else [v / 100.0 for v in rgb_to_cmyk((r, g, b))]

    try:
        doc = Doc(data)
        new_data, stats = {}, new_stats()
        for ob, spaces, state in content_jobs(doc):
            old = doc.stream_bytes(ob)
            out = scan(old, spaces, state, conv, stats)
            if out != old:
                new_data[ob.num] = out
        patches, trims = box_patches(doc, bleed) if bleed else ({}, [])
        raw_out = rewrite(doc, new_data, patches)
    except ValueError as e:
        if bleed and ("bleed" in str(e) or "page" in str(e)):
            print("Nothing was written: " + str(e), file=sys.stderr)
            return 2
        print("This PDF can't be changed safely: something in it is not what this tool expects.", file=sys.stderr)
        print(HOW_ELSE, file=sys.stderr)
        return 2
    except Unsupported as e:
        print("This PDF can't be changed safely: %s." % e, file=sys.stderr)
        print(HOW_ELSE, file=sys.stderr)
        return 2
    except (ValueError, IndexError, KeyError, TypeError, RecursionError):
        print("This PDF can't be changed safely: something in it is not what this tool expects.", file=sys.stderr)
        print(HOW_ELSE, file=sys.stderr)
        return 2
    if not used:
        print("No RGB colours found in the page content: nothing to convert.")
    else:
        print("Converted %d colour%s (%d colour commands) to CMYK:" % (len(used), "" if len(used) == 1 else "s", sum(used.values())))
        for rgb in sorted(used, key=lambda t: (-used[t], t)):
            if rgb in maps:
                print("  %s -> %s   (from --map: the numbers you gave)" % (hexs(rgb), " ".join(percent_text(v) for v in maps[rgb])))
            else:
                cm = rgb_to_cmyk(rgb)
                print("  %s -> %s%s" % (hexs(rgb), " ".join(str(v) for v in cm), "   (black: K only)" if cm == [0, 0, 0, 100] else ""))
        if any(rgb not in maps and rgb_to_cmyk(rgb) == [0, 0, 0, 100] for rgb in used):
            print("Black is K only now, which is right for text and thin lines. But " + BIG_DARK + ". Tell the printer "
                  "which areas need it, or pin that colour with --map when no text uses it.")
    stay = []
    for k, v in sorted(image_spaces(doc).items()):
        if k not in ("DeviceGray", "DeviceCMYK", "mask (1-bit)"):
            stay.append("%d image%s in %s: images stay RGB; convert them in an image editor (GIMP or Krita are free) or ask the printer"
                        % (v, "" if v == 1 else "s", k))
    if stats["inline_images"]:
        stay.append("%d inline image%s: left as they were" % (stats["inline_images"], "" if stats["inline_images"] == 1 else "s"))
    if count_shadings(doc, stats):
        stay.append("gradients (shadings): they stay RGB")
    if stats["other_rgb"]:
        stay.append("%d colour command%s in ICC or calibrated RGB spaces: stay RGB" % (stats["other_rgb"], "" if stats["other_rgb"] == 1 else "s"))
    if stay:
        print("These stay RGB (this tool does not change them):")
        for s in stay:
            print("  - " + s)
    with open(a.output, "wb") as f:
        f.write(raw_out)
    print("Wrote %s" % a.output)
    if bleed:
        t = sorted(set("%.1f x %.1f mm" % (w * 25.4 / 72, h * 25.4 / 72) for w, h in trims))
        print("Wrote TrimBox and BleedBox on %d page%s: the trim is %s (the page less %g mm of bleed on each side)."
              % (len(trims), "" if len(trims) == 1 else "s", " and ".join(t), bleed))
    print("This is still not a PDF/X file: Chrome's PDF has no output intent. `handoff.py pdf %s` says what to tell the shop."
          % a.output)
    print("The colours were converted by a model, not by the printer's profile; a printed proof decides. "
          "Check the file with: cmyk.py check %s --cmyk" % a.output)
    return 0


def rewrite(doc, new_data, patches=None):
    """The same file with some streams replaced (and, where `patches` has an editor for an object number,
    that object's dictionary text edited): /Length fixed and the cross-reference table rebuilt."""
    data = doc.data
    out = bytearray(data[:doc.first_offset])
    offs = {}
    for num in sorted(doc.objs):
        ob = doc.objs[num]
        offs[num] = len(out)
        raw = data[ob.vstart:ob.vend].decode("latin-1")
        fixed = GROUP_CS.sub("/CS /DeviceCMYK", raw) if "/Group" in raw else raw   # a page's blending space follows
        if patches and num in patches:
            fixed = patches[num](fixed)
        if num in new_data:
            body = new_data[num]
            if doc.resolve(ob.value.get("Filter")) is not None:
                body = zlib.compress(body, 9)
            if len(LEN_KEY.findall(fixed)) != 1:
                raise Unsupported("object %d has a /Length it cannot rewrite" % num)
            head = LEN_KEY.sub("/Length %d" % len(body), fixed)
            out += b"%d %d obj\n" % (num, ob.gen) + head.encode("latin-1") + b"\nstream\n" + body + b"\nendstream\nendobj\n"
        elif fixed != raw:
            out += data[ob.start:ob.vstart] + fixed.encode("latin-1") + data[ob.vend:ob.end] + b"\n"
        else:
            out += data[ob.start:ob.end] + b"\n"
    size = max(doc.size, max(doc.objs) + 1 if doc.objs else 1)
    xr = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    for n in range(1, size):
        out += (b"%010d %05d n \n" % (offs[n], doc.objs[n].gen)) if n in offs else b"0000000000 65535 f \n"
    out += b"trailer\n" + doc.trailer_raw + b"\nstartxref\n%d\n%%%%EOF\n" % xr
    return bytes(out)


# ------------------------------------------------------------------------------------------------
# The check command
# ------------------------------------------------------------------------------------------------
def box_text(doc, v):
    v = doc.resolve(v)
    try:
        x0, y0, x1, y1 = [float(doc.resolve(t)) for t in v]
        return "%.1f x %.1f mm" % (abs(x1 - x0) * 25.4 / 72.0, abs(y1 - y0) * 25.4 / 72.0)
    except (TypeError, ValueError):
        return None


def fonts_of(doc):
    out = []
    for ob in doc.objs.values():
        v = ob.value
        if not (isinstance(v, dict) and str(v.get("Type", "")) == "Font") or str(v.get("Subtype", "")).startswith("CIDFont"):
            continue
        sub = str(v.get("Subtype", ""))
        if sub == "Type0":
            kids = doc.resolve(v.get("DescendantFonts")) or []
            kid = doc.resolve(kids[0]) if kids else None
            desc = doc.resolve(kid.get("FontDescriptor")) if isinstance(kid, dict) else None
        else:
            desc = doc.resolve(v.get("FontDescriptor"))
        emb = sub == "Type3" or (isinstance(desc, dict) and any(k in desc for k in ("FontFile", "FontFile2", "FontFile3")))
        out.append({"name": str(v.get("BaseFont", "Type3 font")), "embedded": bool(emb), "type3": sub == "Type3"})
    return out


TYPE3 = ("Type 3 fonts: Chrome writes these for a variable font file (a name like Vazirmatn[wght].ttf), and some "
         "print shops' file checks flag them. Use static font files, one per weight, and export again (print.md section 4).")


def inspect_pdf(path):
    with open(path, "rb") as f:
        doc = Doc(f.read())
    stats = new_stats()
    for ob, spaces, state in content_jobs(doc):
        scan(doc.stream_bytes(ob), spaces, state, None, stats)
    boxes, sizes = [], []
    for p in doc.pages():
        b = {}
        for key in ("MediaBox", "CropBox", "BleedBox", "TrimBox", "ArtBox"):
            t = box_text(doc, doc.inherited(p, key) if key in ("MediaBox", "CropBox") else p.get(key))
            if t:
                b[key] = t
        boxes.append(b)
        sizes.append(b.get("MediaBox", "unknown"))
    fonts = fonts_of(doc)
    return {"file": os.path.basename(path), "pages": len(sizes), "rgb": stats["rgb"], "cmyk": stats["cmyk"], "grey": stats["gray"],
            "other_rgb": stats["other_rgb"], "shadings": count_shadings(doc, stats), "inline_images": stats["inline_images"],
            "image_colour_spaces": image_spaces(doc), "fonts": fonts, "fonts_embedded": all(f["embedded"] for f in fonts),
            "page_mm": sizes, "boxes": boxes}


def cmd_check(a):
    reports, code = [], 0
    for p in a.pdfs:
        if not os.path.isfile(p):
            print("I can't find %s. Check the path." % p, file=sys.stderr)
            return 2
        try:
            reports.append(inspect_pdf(p))
        except Unsupported as e:
            print("I can't read %s: %s. Ask the printer to check it, or export it again from Chrome." % (p, e), file=sys.stderr)
            return 2
        except (ValueError, IndexError, KeyError, TypeError, RecursionError):
            print("I can't read %s: something in it is not what this tool expects." % p, file=sys.stderr)
            return 2
    if a.json:
        print(json.dumps({"files": reports}, indent=1))
    for r in reports:
        left = r["rgb"] + r["other_rgb"]
        if not a.json:
            print(r["file"])
            print("  pages: %d, size %s" % (r["pages"], ", ".join(sorted(set(r["page_mm"])))))
            for i, b in enumerate(r["boxes"][:3]):
                print("  page %d boxes: %s" % (i + 1, ", ".join("%s %s" % kv for kv in b.items()) or "none"))
            if r["boxes"] and not any("TrimBox" in b for b in r["boxes"]):
                print("  no TrimBox in the file: tell the printer the trim size")
            print("  colours in page content: RGB %d, CMYK %d, grey %d%s" % (
                r["rgb"], r["cmyk"], r["grey"], (", ICC/calibrated RGB %d" % r["other_rgb"]) if r["other_rgb"] else ""))
            imgs = r["image_colour_spaces"]
            print("  images: %s" % (", ".join("%d %s" % (v, k) for k, v in sorted(imgs.items())) if imgs else "none"))
            if r["inline_images"] or r["shadings"]:
                print("  also: %d inline images, %d gradients (their colours are not checked)" % (r["inline_images"], r["shadings"]))
            print("  fonts: %s" % ("; ".join("%s (%s)" % (f["name"], "embedded" if f["embedded"] else "NOT embedded") for f in r["fonts"]) or "none"))
            if any(f.get("type3") for f in r["fonts"]):
                print("  " + TYPE3)
            if a.cmyk:
                print("  " + ("FAIL: %d RGB colour command%s left in page content" % (left, "" if left == 1 else "s")
                              if left else "OK: no RGB colour in page content"))
        if a.cmyk and left:
            code = 1
    return code


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cmyk.py", description="Print colour: screen colour to CMYK, and RGB PDFs to CMYK.")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("colours", "colors"):
        p = sub.add_parser(name, help="CMYK numbers, what they print as, and the shift")
        p.add_argument("colours", nargs="+", help='colours like "#D9A02E", or a recipe like "cmyk:60,40,40,100"')
        p.add_argument("--paper", choices=sorted(PAPERS), default="coated", help="the paper the estimate is for (default coated)")
        p.add_argument("--json", action="store_true")
        p.set_defaults(fn=cmd_colours)
    p = sub.add_parser("pdf", help="make the RGB colours of a PDF CMYK")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--map", action="append", help='pin a colour to the brand guide numbers: "#E5471B=0,80,95,0"')
    p.add_argument("--bleed", metavar="MM", help="write TrimBox and BleedBox: the trim is the page less this bleed on each side")
    p.set_defaults(fn=cmd_pdf)
    p = sub.add_parser("check", help="colours, images, fonts and boxes of PDFs")
    p.add_argument("pdfs", nargs="+")
    p.add_argument("--cmyk", action="store_true", help="exit 1 if RGB colour is left in the page content")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("swatches", help="an SVG strip: screen colour next to the printed estimate")
    p.add_argument("colours", nargs="+")
    p.add_argument("--paper", choices=sorted(PAPERS), default="coated", help="the paper the estimate is for (default coated)")
    p.add_argument("--out", default="proof.svg")
    p.set_defaults(fn=cmd_swatches)
    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

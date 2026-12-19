#!/usr/bin/env python3
"""
glyph_check.py - will any character render as a box? Check font files against Kurdish,
Arabic, Latin and UI-symbol sets, or against the characters a project actually uses.

Needs fontTools (and brotli for .woff2):
    python -m pip install fonttools brotli
--joins also needs HarfBuzz's Python package:
    python -m pip install uharfbuzz

Usage:
    python glyph_check.py Font-Regular.ttf                      # standard sets
    python glyph_check.py Kurdish.woff2 Latin.ttf --stack       # also: what neither covers
    python glyph_check.py fonts/*.ttf --scan src                # every char used in src/
    python glyph_check.py Font.otf --text "ڕێگای ئازادی ٢٠٢٦"     # a specific string
    python glyph_check.py Font.otf --sets kurdish,digits        # pick sets
    python glyph_check.py Font.otf --joins --sets kurdish,arabic  # do the letters really join?
    python glyph_check.py --pair Latin.ttf Kurdish.ttf          # how much larger to set the Kurdish

Sets: kurdish, arabic, harakat, digits, digits-fa, punct-ar, latin, symbols.
Format characters (ZWNJ, LRM, RLM...) are skipped: the shaping engine handles them.
--joins: a font can have a letter in its character map and still not join it, so the letter shows
in its standalone shape inside a word. This shapes each joining letter alone, then with a zero width
joiner after it (first form), on both sides (middle) and before it (last form), and fails a letter
whose forms are the standalone glyph. Run it on any font before it goes into a Kurdish piece.
--pair: at the same point size Kurdish reads smaller than Latin, by an amount that depends mostly on
the Kurdish face. This measures the Latin x-height and capitals against the Kurdish letter bodies
(و ه م ص: no dots, no tall stroke) and tall letters (ا ل ک), and gives the size at which each pair
matches and a place to start between them (their geometric mean). Decide by eye from renders.
Exit code: 1 if anything in the requested text/sets is missing from the stack or does not join, else 0.
--pair exits 0, or 2 when a font is not what its place says (the Latin face first, the Kurdish second).
"""
import argparse
import io
import os
import sys
import unicodedata

SETS = {
    # Sorani Kurdish alphabet (Arabic script), including both heh forms it uses.
    "kurdish": "ئابپتجچحخدرڕزژسشعغفڤقکگلڵمنھەوۆیێه",
    "arabic": "ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي",
    "harakat": "ًٌٍَُِّْ",
    "digits": "0123456789٠١٢٣٤٥٦٧٨٩",
    "digits-fa": "۰۱۲۳۴۵۶۷۸۹",
    "punct-ar": "،؛؟٪٫٬ـ«»",
    "latin": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,:;!?'\"()[]-/&@#%+=“”‘’…–—•·×©",
    "symbols": "→←↑↓✓✕★☆●○▸▾➜✎✔✖",
}
DEFAULT_SETS = ["kurdish", "arabic", "digits", "punct-ar", "latin", "symbols"]
SCAN_EXTS = {".html", ".htm", ".jsx", ".tsx", ".js", ".ts", ".vue", ".svelte", ".astro", ".mdx",
             ".md", ".json", ".arb", ".dart", ".css", ".scss", ".txt", ".yaml", ".yml", ".po"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", ".dart_tool", "ios", "android",
             "macos", "linux", "windows", "coverage", ".cache", ".design-options"}


# Joining type of the Arabic-script letters that join, from Unicode 18.0.0 ArabicShaping.txt
# (https://www.unicode.org/Public/UCD/latest/ucd/ArabicShaping.txt), blocks 0600-06FF, 0750-077F and
# 08A0-08FF. D = joins on both sides, R = joins only to the letter before it (on its right).
# Letters of type U (ء) and C (tatweel) are left out: nothing to check.
JOINING_D = "0620 0626 0628 062A-062E 0633-063F 0641-0647 0649-064A 066E-066F 0678-0687 069A-06BF 06C1-06C2 " \
            "06CC 06CE 06D0-06D1 06FA-06FC 06FF 0750-0758 075C-076A 076D-0770 0772 0775-0777 077A-077F " \
            "08A0-08A9 08AF-08B0 08B3-08B8 08BA-08C8"
JOINING_R = "0622-0625 0627 0629 062F-0632 0648 0671-0673 0675-0677 0688-0699 06C0 06C3-06CB 06CD 06CF " \
            "06D2-06D3 06D5 06EE-06EF 0759-075B 076B-076C 0771 0773-0774 0778-0779 08AA-08AC 08AE " \
            "08B1-08B2 08B9"
ZWJ = "\u200d"


def joining_table():
    table = {}
    for kind, spec in (("D", JOINING_D), ("R", JOINING_R)):
        for part in spec.split():
            lo, _, hi = part.partition("-")
            for cp in range(int(lo, 16), int(hi or lo, 16) + 1):
                table[cp] = kind
    return table


def load_shaper(path, index):
    """A HarfBuzz font for face number `index` of the file (woff and woff2 are unpacked first)."""
    import uharfbuzz as hb
    if path.lower().endswith((".woff", ".woff2")):
        from fontTools.ttLib import TTFont
        f = TTFont(path)
        f.flavor = None
        buf = io.BytesIO()
        f.save(buf)
        data = buf.getvalue()
    else:
        with open(path, "rb") as fh:
            data = fh.read()
    return hb.Font(hb.Face(hb.Blob(data), index))


def letter_glyphs(font, ch, before, after):
    """The glyphs the font draws for ch, with a joiner before and/or after it (the joiner itself is dropped)."""
    import uharfbuzz as hb
    text = (ZWJ if before else "") + ch + (ZWJ if after else "")
    buf = hb.Buffer()
    buf.add_codepoints([ord(c) for c in text])
    buf.direction, buf.script = "rtl", "Arab"
    buf.flags = hb.BufferFlags.REMOVE_DEFAULT_IGNORABLES
    hb.shape(font, buf, {})
    mine = [i.codepoint for i in buf.glyph_infos if i.cluster == (1 if before else 0)]
    return tuple(mine or [i.codepoint for i in buf.glyph_infos])


def check_joins(font, letters, table):
    """Return {letter: problem text} for the letters that do not join. Two glyphs the same = no join."""
    bad = {}
    for ch in letters:
        alone = letter_glyphs(font, ch, False, False)
        first = letter_glyphs(font, ch, False, True)
        last = letter_glyphs(font, ch, True, False)
        no_first = table[ord(ch)] == "D" and first == alone
        no_last = last == alone
        if no_first and no_last:
            bad[ch] = "it shows in its standalone shape inside words, cut off from the letters on both sides"
        elif no_last:
            bad[ch] = ("it shows in its standalone shape after another letter (and at the end of a word), "
                       "cut off from the letter before it")
        elif no_first:
            bad[ch] = "it shows in its standalone shape at the start of a word, cut off from the letter after it"
    return bad


def load_cmaps(path):
    """Return a list of (label, set_of_codepoints, (path, face number)) for a font file or collection."""
    from fontTools.ttLib import TTFont, TTCollection
    out = []
    if path.lower().endswith((".ttc", ".otc")):
        coll = TTCollection(path, lazy=True)
        fonts = list(coll.fonts)
    else:
        fonts = [TTFont(path, lazy=True)]
    for f in fonts:
        cmap = f.getBestCmap() or {}
        name = f["name"]
        family = (name.getDebugName(16) or name.getDebugName(1) or os.path.basename(path))
        style = name.getDebugName(17) or name.getDebugName(2) or ""
        out.append((f"{family} {style}".strip() + f"  [{os.path.basename(path)}]", set(cmap.keys()),
                    (path, len(out))))
    return out


def scan_chars(root):
    """Map every non-ASCII, visible character used under root to its first location."""
    found = {}
    paths = [root] if os.path.isfile(root) else []
    if not paths:
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith(".")]
            for fn in files:
                if os.path.splitext(fn)[1].lower() in SCAN_EXTS:
                    paths.append(os.path.join(d, fn))
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="ignore") as fh:
                for i, line in enumerate(fh, 1):
                    for ch in line:
                        if ord(ch) > 127 and ch not in found and visible(ch):
                            found[ch] = f"{os.path.relpath(p, root) if os.path.isdir(root) else p}:{i}"
        except OSError:
            pass
    return found


def visible(ch):
    cat = unicodedata.category(ch)
    return not (cat.startswith("C") or cat.startswith("Z"))


def describe(ch):
    try:
        name = unicodedata.name(ch)
    except ValueError:
        name = "UNNAMED"
    return f"{ch}  U+{ord(ch):04X}  {name}"


PAIR_BODY = "وهمص"  # letter bodies with no dots and no tall stroke
PAIR_TALL = "الک"  # alef, lam and keheh: the tall strokes


def glyph_top(font, ch):
    """Top of a character's outline in font units; None when the font lacks it or it has no outline."""
    from fontTools.pens.boundsPen import BoundsPen
    gid = (font.getBestCmap() or {}).get(ord(ch))
    if gid is None:
        return None
    gs = font.getGlyphSet()
    pen = BoundsPen(gs)
    gs[gid].draw(pen)
    return pen.bounds[3] if pen.bounds else None


def pair_sizes(latin_path, kurdish_path):
    """The Latin and Kurdish heights in ems and the size factors, or (None, problems)."""
    import math
    import statistics
    from fontTools.ttLib import TTFont

    def font(path):
        return TTFont(path, fontNumber=0) if path.lower().endswith((".ttc", ".otc")) else TTFont(path)

    lat, kur = font(latin_path), font(kurdish_path)
    problems = []
    os2 = lat["OS/2"] if "OS/2" in lat else None
    x = getattr(os2, "sxHeight", 0) or glyph_top(lat, "x")
    cap = getattr(os2, "sCapHeight", 0) or glyph_top(lat, "H")
    if not x or not cap:
        problems.append("the first font has no Latin x or H, so it isn't the Latin face (give the Latin face first)")
    body = [v for v in (glyph_top(kur, c) for c in PAIR_BODY) if v]
    tall = [v for v in (glyph_top(kur, c) for c in PAIR_TALL) if v]
    if len(body) < 2 or len(tall) < 2:
        problems.append("the second font has no Kurdish letters (%s, %s), so it isn't the Kurdish face" % (
            " ".join(PAIR_BODY), " ".join(PAIR_TALL)))
    if problems:
        return None, problems
    lu, ku = lat["head"].unitsPerEm, kur["head"].unitsPerEm
    r = {"latin_x_height": x / lu, "latin_capitals": cap / lu,
         "kurdish_bodies": statistics.median(body) / ku, "kurdish_tall": statistics.median(tall) / ku}
    r["body_match"] = r["latin_x_height"] / r["kurdish_bodies"]
    r["tall_match"] = r["latin_capitals"] / r["kurdish_tall"]
    r["start"] = math.sqrt(r["body_match"] * r["tall_match"])
    return {k: round(v, 3 if k.startswith(("latin", "kurdish")) else 2) for k, v in r.items()}, []


def report_pair(paths, as_json):
    import json
    if len(paths) != 2:
        print("--pair takes two fonts: the Latin face first, then the Kurdish one.", file=sys.stderr)
        sys.exit(2)
    r, problems = pair_sizes(*paths)
    if problems:
        for msg in problems:
            print("--pair: " + msg, file=sys.stderr)
        sys.exit(2)
    if as_json:
        print(json.dumps(r))
        return
    print("Latin   %s: x-height %.3f em, capitals %.3f em" % (os.path.basename(paths[0]), r["latin_x_height"], r["latin_capitals"]))
    print("Kurdish %s: letter bodies (%s) %.3f em, tall letters (%s) %.3f em" % (
        os.path.basename(paths[1]), " ".join(PAIR_BODY), r["kurdish_bodies"], " ".join(PAIR_TALL), r["kurdish_tall"]))
    print("The Kurdish letter bodies match the Latin x-height at %.2fx the Latin size; its tall letters match"
          " the Latin capitals at %.2fx." % (r["body_match"], r["tall_match"]))
    if r["start"] <= 1.02:
        print("Start at %.2fx: this Kurdish face already reads about as large as the Latin, so it needs no"
              " enlarging." % r["start"])
    else:
        print("Start at %.2fx the Latin size, between the two: matching the bodies alone looks too big." % r["start"])
    print("Render a real Kurdish line beside the Latin at %.2fx, %.2fx and %.2fx, side by side, and let the eye"
          " decide." % (r["start"] - 0.04, r["start"], r["start"] + 0.04))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fonts", nargs="+", help="font files (.ttf .otf .woff .woff2 .ttc)")
    ap.add_argument("--pair", action="store_true",
                    help="the Latin face, then the Kurdish face: how much larger to set the Kurdish")
    ap.add_argument("--json", action="store_true", help="with --pair, print the numbers as JSON")
    ap.add_argument("--sets", help="comma-separated sets (default: %s)" % ",".join(DEFAULT_SETS))
    ap.add_argument("--text", help="check this exact text")
    ap.add_argument("--scan", help="check every character used in this folder or file")
    ap.add_argument("--stack", action="store_true", help="treat the fonts as one fallback stack")
    ap.add_argument("--joins", action="store_true",
                    help="also check that every joining letter the font has really joins (needs uharfbuzz)")
    a = ap.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        import fontTools  # noqa: F401
    except ImportError:
        print("fontTools is not installed. Run:  python -m pip install fonttools brotli", file=sys.stderr)
        sys.exit(2)

    if a.pair:
        for path in a.fonts:
            if not os.path.exists(path):
                print(f"Font not found: {path}", file=sys.stderr)
                sys.exit(2)
        report_pair(a.fonts, a.json)
        sys.exit(0)

    if a.joins:
        try:
            import uharfbuzz  # noqa: F401
        except ImportError:
            print("--joins needs HarfBuzz's Python package. Run:  python -m pip install uharfbuzz", file=sys.stderr)
            sys.exit(2)

    fonts = []
    for path in a.fonts:
        if not os.path.exists(path):
            print(f"Font not found: {path}", file=sys.stderr)
            sys.exit(2)
        try:
            fonts.extend(load_cmaps(path))
        except Exception as e:  # unreadable or needs brotli
            hint = " (install brotli for .woff2)" if path.lower().endswith(".woff2") else ""
            print(f"Could not read {path}: {e}{hint}", file=sys.stderr)
            sys.exit(2)

    # what to check: label -> {char: where}
    checks = {}
    if a.text:
        checks["text"] = {ch: "--text" for ch in a.text if visible(ch) and ord(ch) > 32}
    if a.scan:
        checks["project"] = scan_chars(a.scan)
    if a.sets or not checks:
        names = [s.strip() for s in (a.sets.split(",") if a.sets else DEFAULT_SETS)]
        for n in names:
            if n not in SETS:
                print(f"Unknown set '{n}'. Choose from: {', '.join(SETS)}", file=sys.stderr)
                sys.exit(2)
            checks[n] = {ch: n for ch in SETS[n]}

    any_missing_in_stack = False
    table = joining_table()
    letters = list(dict.fromkeys(ch for chars in checks.values() for ch in chars if ord(ch) in table))
    any_join_fail = False
    for label, cps, src in fonts:
        print(f"\n{label}  ({len(cps)} characters mapped)")
        for cname, chars in checks.items():
            missing = [ch for ch in chars if ord(ch) not in cps]
            total = len(chars)
            mark = "OK " if not missing else "!! "
            line = f"  {mark}{cname}: {total - len(missing)}/{total}"
            if missing:
                line += "  missing: " + " ".join(missing[:40]) + (" ..." if len(missing) > 40 else "")
            print(line)
        if a.joins:
            here = [ch for ch in letters if ord(ch) in cps]
            absent = [ch for ch in letters if ord(ch) not in cps]
            bad = check_joins(load_shaper(*src), here, table) if here else {}
            if bad:
                any_join_fail = True
            print(f"  {'!! ' if bad else 'OK '}joins: {len(here) - len(bad)}/{len(here)} letters join")
            for ch, why in bad.items():
                print(f"     {ch} (U+{ord(ch):04X}) doesn't join in {label}: {why}")
            if absent:
                print("  joins: not checked, no glyph in this font: " + " ".join(absent)
                      + "  (the missing-character check covers these)")

    if len(fonts) > 1 or a.stack:
        union = set().union(*[f[1] for f in fonts])
        print("\nAs one stack (first font that has the character wins):")
        for cname, chars in checks.items():
            missing = [ch for ch in chars if ord(ch) not in union]
            if missing:
                any_missing_in_stack = True
                print(f"  !! {cname}: {len(missing)} character(s) in NO font:")
                for ch in missing[:60]:
                    print(f"     {describe(ch)}   ({chars[ch]})")
            else:
                print(f"  OK {cname}: every character is covered")
    else:
        cps = fonts[0][1]
        for cname, chars in checks.items():
            missing = [ch for ch in chars if ord(ch) not in cps]
            if missing and cname in ("text", "project"):
                any_missing_in_stack = True
                print(f"\nMissing from this font ({cname}):")
                for ch in missing[:60]:
                    print(f"  {describe(ch)}   ({chars[ch]})")
            elif missing and cname in ("kurdish", "arabic", "digits", "latin"):
                any_missing_in_stack = True

    if any_join_fail:
        print("\nA letter that does not join shows in its standalone shape inside words: a gap or a stub where"
              " the join should be. Swap the font, or the letter will look wrong in every Kurdish word that uses it.")
    print("\nMissing characters fall back to another font (mixed look) or print as boxes in PDFs."
          " Swap the font, add a fallback that has them, or replace the symbol with an SVG icon.")
    sys.exit(1 if any_missing_in_stack or any_join_fail else 0)


if __name__ == "__main__":
    main()

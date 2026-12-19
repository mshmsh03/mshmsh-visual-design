"""Task 3: barcode bar height and grounds. GS1 fails a symbol whose bars are too short (truncation):
22.86 mm at 100%, 18.29 mm at 80%, 27.43 mm at 120%, 45.72 mm at 200%. ean13.py must never draw
shorter bars, must refuse a shorter height or a label that is too small and name the height needed, and
must offer 'bars straight on the pack colour' beside a white box. Dark bars (black, dark blue, green,
brown) are fine on a red, orange, yellow or white ground; red, orange and yellow must never be the bars."""
import re

NEEDED = {80: 18.29, 100: 22.86, 120: 27.43, 200: 45.72}
CODE = "4006381333931"


def bar_heights(svg):
    return [float(h) for h in re.findall(r'<rect x="[\d.]+" y="0" width="[\d.]+" height="([\d.]+)"/>', svg)]


def run(ctx):
    ean = ctx.sd / "scripts" / "ean13.py"
    w = ctx.out / "barcode_height"
    w.mkdir(parents=True, exist_ok=True)

    def say(*a):
        r = ctx.py(ean, *a)
        return r, r.stdout + r.stderr

    # ---- the drawn bars are never shorter than GS1's number ------------------------------------------------
    for mag, need in NEEDED.items():
        for text in (True, False):
            out = w / ("m%d%s.svg" % (mag, "" if text else "-notext"))
            r, o = say(CODE, "--mag", str(mag), "--out", str(out), *([] if text else ["--no-text"]))
            hs = bar_heights(out.read_text(encoding="utf-8")) if out.exists() else []
            ctx.step("bars at %d%%%s are at least %.2f mm tall (the shortest drawn: %s)"
                     % (mag, "" if text else " without digits", need, min(hs) if hs else "none"),
                     r.returncode == 0 and bool(hs) and min(hs) >= need - 0.0049, o)
    r, o = say(CODE, "--mag", "80", "--check")
    ctx.step("the size line names the bar height (18.29 mm at 80%) so the designer sees it", "18.29" in o, o)
    r, o = say(CODE, "--check")
    ctx.step("the size line names the bar height (22.86 mm at 100%)", "22.86" in o, o)

    # ---- a shorter bar height is refused, with the height needed ----------------------------------------------
    for mag, h, need in ((100, "20", "22.86"), (80, "18", "18.29"), (120, "25", "27.43")):
        out = w / ("short%d.svg" % mag)
        out.unlink() if out.exists() else None
        r, o = say(CODE, "--mag", str(mag), "--bar-height", h, "--out", str(out))
        ctx.step("--bar-height %s at %d%% is refused (exit 2), names %s mm, and writes no file" % (h, mag, need),
                 r.returncode == 2 and need in o and not out.exists(), o)
    out = w / "tall.svg"
    r, o = say(CODE, "--mag", "80", "--bar-height", "18.29", "--out", str(out))
    hs = bar_heights(out.read_text(encoding="utf-8")) if out.exists() else []
    ctx.step("--bar-height 18.29 at 80% is allowed, and the bars are that tall", r.returncode == 0 and hs and min(hs) >= 18.285, o)
    out = w / "taller.svg"
    r, o = say(CODE, "--mag", "100", "--bar-height", "30", "--out", str(out))
    hs = bar_heights(out.read_text(encoding="utf-8")) if out.exists() else []
    ctx.step("a taller bar (30 mm at 100%) is drawn as asked", r.returncode == 0 and bool(hs) and 29.99 < min(hs) < 30.01, o)
    r, o = say(CODE, "--bar-height", "abc")
    ctx.step("--bar-height that is not a number exits 2", r.returncode == 2, o)

    # ---- a label that is too small ---------------------------------------------------------------------------
    r, o = say(CODE, "--mag", "80", "--label", "40x30", "--check")
    ctx.step("a 40 x 30 mm label fits the barcode at 80% (29.83 x 20.74 mm)", r.returncode == 0 and "fits" in o.lower(), o)
    r, o = say(CODE, "--mag", "80", "--label", "30x20", "--check")
    ctx.step("a 30 x 20 mm label is too small at 80% (20.74 mm tall is needed): exit 2, the height named, 'too small'",
             r.returncode == 2 and "20.74" in o and "too small" in o.lower(), o)
    r, o = say(CODE, "--mag", "80", "--label", "25x20", "--check")
    ctx.step("a 25 x 20 mm label is too small even at 80%: the message says so and suggests another pack face, not a shorter code",
             r.returncode == 2 and "too small" in o.lower() and re.search(r"another|different|bigger|larger", o, re.I)
             and "29.83" in o, o)
    r, o = say(CODE, "--mag", "100", "--label", "35x30", "--check")
    ctx.step("35 x 30 mm is too small at 100% (37.29 mm wide) but the message says it fits at 93%",
             r.returncode == 2 and "37.29" in o and "93%" in o, o)
    out = w / "label.svg"
    out.unlink() if out.exists() else None
    r, o = say(CODE, "--mag", "100", "--label", "35x20", "--out", str(out))
    ctx.step("a label that is too small writes no SVG", r.returncode == 2 and not out.exists(), o)
    r, o = say(CODE, "--label", "big")
    ctx.step("--label that is not WxH exits 2", r.returncode == 2, o)

    # ---- bar colours ------------------------------------------------------------------------------------------
    for name, col in (("black", "#000000"), ("dark blue", "#0A2A66"), ("dark green", "#0B4F2A"), ("dark brown", "#4A2C17")):
        r, o = say(CODE, "--bar", col, "--out", str(w / "c.svg"))
        ctx.step("%s bars (%s) are accepted without a warning" % (name, col), r.returncode == 0 and "warning" not in o.lower(), o)
    for name, col in (("red", "#D32F2F"), ("orange", "#E85D04"), ("yellow", "#F2C200"), ("pink", "#FF4081")):
        out = w / "bad.svg"
        out.unlink() if out.exists() else None
        r, o = say(CODE, "--bar", col, "--out", str(out))
        ctx.step("%s bars (%s) are refused: exit 2, the reason in plain words, no file written" % (name, col),
                 r.returncode == 2 and re.search(r"red light|red spectrum|can.?t see|cannot see", o, re.I) and not out.exists(), o)

    # ---- the ground: a white box, or the pack colour ---------------------------------------------------------
    out = w / "white.svg"
    r, o = say(CODE, "--out", str(out))
    s = out.read_text(encoding="utf-8")
    ctx.step("the default is a white box behind the bars (as before)", re.search(r'<rect width="[\d.]+" height="[\d.]+" fill="#FFFFFF"/>', s) is not None, s[:400])
    out = w / "none.svg"
    r, o = say(CODE, "--ground", "none", "--out", str(out))
    s = out.read_text(encoding="utf-8") if out.exists() else ""
    ctx.step("--ground none draws only the bars: no white box, so the bars sit straight on the pack colour",
             r.returncode == 0 and bool(s) and "#FFFFFF" not in s.upper() and "<rect width=" not in s and "straight on" in o.lower(), o + s[:300])
    for name, col in (("orange", "#E85D04"), ("red", "#D32F2F"), ("yellow", "#F2C200")):
        out = w / ("on-%s.svg" % name)
        r, o = say(CODE, "--ground", col, "--out", str(out))
        s = out.read_text(encoding="utf-8") if out.exists() else ""
        ctx.step("black bars straight on a %s ground (%s) are allowed, and the ground is drawn in the SVG" % (name, col),
                 r.returncode == 0 and col.upper() in s.upper(), o)
    for name, col in (("dark blue", "#1A3A8A"), ("dark green", "#14532D"), ("black", "#111111")):
        out = w / "dark-ground.svg"
        out.unlink() if out.exists() else None
        r, o = say(CODE, "--ground", col, "--out", str(out))
        ctx.step("black bars on a %s ground (%s) are refused: the scanner sees both as dark" % (name, col),
                 r.returncode == 2 and re.search(r"dark|too alike|contrast", o, re.I) and not out.exists(), o)
    r, o = say(CODE, "--ground", "#87CEEB", "--out", str(w / "lb.svg"))
    ctx.step("a light blue ground gets a warning to test-scan the proof (it is the middle case)", r.returncode == 0 and "test-scan" in o.lower(), o)
    r, o = say(CODE, "--ground", "nonsense")
    ctx.step("--ground that is not a colour exits 2", r.returncode == 2, o)

    # ---- the packaging rules say the same ---------------------------------------------------------------------
    pk = (ctx.sd / "references" / "packaging.md").read_text(encoding="utf-8")
    sec = pk.split("## 7.", 1)[1].split("\n## ", 1)[0] if "## 7." in pk else ""
    ctx.step("packaging.md section 7 gives the bar heights (22.86 mm at 100%, 18.29 mm at 80%) and says a small label needs another pack face",
             "22.86" in sec and "18.29" in sec and re.search(r"another|different pack face|bigger face", sec, re.I) is not None, sec[:200])
    ctx.step("packaging.md section 7 says dark bars can sit straight on a red, orange, yellow or white ground, and offers that beside a white box",
             re.search(r"straight on", sec) and re.search(r"white box", sec) and "--ground" in sec
             and re.search(r"red, orange, yellow or white|white, yellow, orange or red", sec), sec[:200])
    ctx.step("packaging.md section 7 still says red, orange and yellow must not be the bars",
             re.search(r"(never|must not|not)[^.\n]*(red, orange (and|or) yellow)[^.\n]*bars|bars[^.\n]*never[^.\n]*red", sec, re.I) is not None, sec[:200])
    ctx.step("packaging.md section 7 names the source (GS1 Canada EAN/UPC Symbol Reference)", "gs1ca.org" in sec, "")

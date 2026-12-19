"""scripts/logo_gaps.py: thin gaps between inked areas (research_gd.md section 6, item 3), the sticker cut cell
in logo-sheet.html, and the two lines in identity.md. Test PNGs are drawn with Pillow in ctx.out."""
import json
import re
import shutil
import subprocess
import sys

PPMM = 32          # test PNGs are drawn at 32 pixels per mm: 25 mm wide = 800 px
W = 25


def run(ctx):
    sheet = (ctx.sd / "assets" / "logo-sheet.html").read_text(encoding="utf-8")
    ident = (ctx.sd / "references" / "identity.md").read_text(encoding="utf-8")
    script = ctx.sd / "scripts" / "logo_gaps.py"

    # --- the guide and the sheet say it (no Pillow needed)
    ctx.step("identity.md names logo_gaps.py and the 0.3 mm figure, marked as a rule of thumb",
             "logo_gaps.py" in ident and "0.3 mm" in ident and
             re.search(r"rule of thumb", ident, re.I) is not None, "identity.md")
    ctx.step("identity.md logo tests name the sticker cut (kiss-cut) and the backing shape",
             re.search(r"kiss-cut|sticker cut", ident, re.I) is not None and "backing" in ident.lower())
    ctx.step("logo-sheet.html has a 'Sticker cut' cell: a thick outline round the outside shape, and the backing-shape note",
             "Sticker cut" in sheet and "feMorphology" in sheet and "backing shape" in sheet)
    if ctx.can_render:
        for f in (ctx.root / "tests" / "fixtures").glob("*.svg"):
            shutil.copy(f, ctx.out / f.name)
        (ctx.out / "sheet2.html").write_text(sheet.replace('  // "comp-1.png", "comp-2.png",', ""), encoding="utf-8")
        r = subprocess.run([ctx.node, str(ctx.sd / "scripts" / "shoot.mjs"), "sheet2.html", "shots2", "--sizes=1600x1200",
                            "--name=sticker", '--selector=.cell.sticker'],
                           cwd=ctx.out, capture_output=True, text=True, timeout=180)
        pngs = list((ctx.out / "shots2").glob("sticker-*.png"))
        ctx.step("the sticker cell renders on its own (a '.cell.sticker' element is on the sheet)",
                 r.returncode == 0 and bool(pngs) and pngs[0].stat().st_size > 2000, r.stdout + r.stderr)
    else:
        ctx.skip("sticker cell renders", "needs Node 22+ and a browser")

    if not script.exists():
        ctx.step("scripts/logo_gaps.py exists", False, str(script))
        return
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        ctx.skip("logo_gaps.py on drawn test logos", "Pillow is not installed")
        return

    def draw(name, shapes, w_px=PPMM * W, h_px=PPMM * 12, alpha=False, upscale=4):
        """shapes: ('rect', x0, y0, x1, y1) or ('poly', [(x, y)...]) in mm. Black ink on white or transparent."""
        k = PPMM * upscale
        im = Image.new("RGBA" if alpha else "RGB", (w_px * upscale, h_px * upscale), (0, 0, 0, 0) if alpha else "white")
        dr = ImageDraw.Draw(im)
        for s in shapes:
            if s[0] == "rect":
                dr.rectangle([s[1] * k, s[2] * k, s[3] * k, s[4] * k], fill="black")
            elif s[0] == "poly":
                dr.polygon([(x * k, y * k) for x, y in s[1]], fill="black")
            elif s[0] == "disc":
                dr.ellipse([(s[1] - s[3]) * k, (s[2] - s[3]) * k, (s[1] + s[3]) * k, (s[2] + s[3]) * k], fill="black")
        im = im.resize((w_px, h_px), Image.BOX)
        p = ctx.out / name
        im.save(p)
        return p

    def gaps(png, *extra, width=W):
        r = ctx.py(script, png, "--width-mm", width, "--json", *extra)
        try:
            data = json.loads(r.stdout)
        except ValueError:
            data = None
        return r, data

    # two bars; the second starts g mm to the right of the first one's end
    def bars(g, **kw):
        return [("rect", 2, 2, 11, 10), ("rect", 11 + g, 2, 22, 10)]

    p02 = draw("bars_02.png", bars(0.2))
    r, data = gaps(p02)
    found = data["gaps"] if data else []
    ctx.step("two bars 0.2 mm apart at 25 mm wide: reported, exit 1", r.returncode == 1 and len(found) == 1,
             r.stdout + r.stderr)
    if found:
        g = found[0]
        ctx.step("the gap is placed in mm from the top left (x about 11, y 2 to 10) and sized about 0.2 mm",
                 abs(g["x_mm"] - 10.9) < 0.4 and abs(g["x_mm"] + g["w_mm"] - 11.3) < 0.5 and 1.5 < g["y_mm"] < 2.6
                 and 7 < g["h_mm"] < 8.8 and 0.1 <= g["gap_mm"] <= 0.3, json.dumps(g))
    r = ctx.py(script, p02, "--width-mm", W)
    ctx.step("the text report names the size and says what to do, and exits 1",
             r.returncode == 1 and "0.2" in r.stdout and "mm" in r.stdout and "thin gap" in r.stdout.lower(), r.stdout)

    p05 = draw("bars_05.png", bars(0.5))
    r, data = gaps(p05)
    ctx.step("two bars 0.5 mm apart: not reported, exit 0", r.returncode == 0 and data is not None and data["gaps"] == [],
             r.stdout + r.stderr)

    solid = draw("solid.png", [("rect", 2, 2, 12, 5), ("rect", 2, 2, 5, 11), ("disc", 18, 7, 4)])  # an L and a disc
    r, data = gaps(solid)
    ctx.step("a solid shape (an L with sharp inner corners and a disc): not reported",
             r.returncode == 0 and data is not None and data["gaps"] == [], r.stdout + r.stderr)

    r, data = gaps(p02, width=100)
    ctx.step("the same 0.2 mm logo drawn at 100 mm wide (the gap is 0.8 mm there): not reported",
             r.returncode == 0 and data is not None and data["gaps"] == [], r.stdout + r.stderr)

    r, data = gaps(p02, "--min-gap", "0.1")
    ctx.step("--min-gap 0.1 lets the 0.2 mm gap pass", r.returncode == 0 and data is not None and data["gaps"] == [])

    # pixels per mm come from the width: a tall PNG, 25 mm wide, 0.5 mm gap, 75 mm tall
    tall = draw("tall.png", [("rect", 2, 2, 11, 70), ("rect", 11.5, 2, 22, 70)], h_px=PPMM * 75)
    r, data = gaps(tall)
    ctx.step("a tall PNG (25 mm wide, 75 mm tall) with a 0.5 mm gap: not reported (mm come from the width, not the height)",
             r.returncode == 0 and data is not None and data["gaps"] == [], r.stdout + r.stderr)
    tall2 = draw("tall2.png", [("rect", 2, 40, 11, 70), ("rect", 11.2, 40, 22, 70)], h_px=PPMM * 75)
    r, data = gaps(tall2)
    found = data["gaps"] if data else []
    ctx.step("a tall PNG with a 0.2 mm gap low on the page: reported at y about 40 to 70 mm",
             r.returncode == 1 and len(found) == 1 and 39 < found[0]["y_mm"] < 41 and found[0]["h_mm"] > 28, json.dumps(found))

    # the closing shape is a disc, not a square: a diagonal channel 0.4 mm wide is wider than 0.3 mm
    d = 0.4 * 2 ** 0.5   # horizontal distance between two 45-degree edges for a 0.4 mm channel
    diag = draw("diag.png", [("poly", [(2, 2), (12, 2), (2, 12)]), ("poly", [(12 + d, 2), (22, 2), (22, 12), (2 + d, 12)])],
                h_px=PPMM * 14)
    r, data = gaps(diag)
    ctx.step("a diagonal channel 0.4 mm wide: not reported (a square element would flag it)",
             r.returncode == 0 and data is not None and data["gaps"] == [], r.stdout + r.stderr)

    # a transparent ground works like a white one
    pt = draw("bars_02_alpha.png", bars(0.2), alpha=True)
    r, data = gaps(pt)
    ctx.step("a transparent ground: the same 0.2 mm gap is reported", r.returncode == 1 and data and len(data["gaps"]) == 1,
             r.stdout + r.stderr)

    # a small hole (a counter): also thin, also reported
    hole = draw("hole.png", [("rect", 2, 2, 20, 10)])
    from PIL import ImageDraw as _D
    im = Image.open(hole).convert("RGB")
    _D.Draw(im).rectangle([10 * PPMM, 5 * PPMM, 10 * PPMM + 6, 5 * PPMM + 40], fill="white")   # 0.19 mm x 1.25 mm slot
    im.save(ctx.out / "slot.png")
    r, data = gaps(ctx.out / "slot.png")
    ctx.step("a 0.19 mm slot inside a solid shape: reported", r.returncode == 1 and data and len(data["gaps"]) == 1,
             r.stdout + r.stderr)

    # without Pillow: say how to get it, exit 2
    code = ("import sys, runpy; sys.modules['PIL'] = None; sys.argv = ['logo_gaps.py', %r, '--width-mm', '25']; "
            "runpy.run_path(%r, run_name='__main__')" % (str(p02), str(script)))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    ctx.step("without Pillow it says 'python -m pip install pillow' and exits 2",
             r.returncode == 2 and "pip install pillow" in (r.stdout + r.stderr), r.stdout + r.stderr)

    r = ctx.py(script, ctx.out / "nope.png", "--width-mm", W)
    ctx.step("a missing file exits 2 with a plain message", r.returncode == 2 and (r.stdout + r.stderr).strip() != "")
    r = ctx.py(script, p02, "--width-mm", "0")
    ctx.step("--width-mm 0 exits 2", r.returncode == 2)

    # the research figure is cited in the script
    text = script.read_text(encoding="utf-8")
    ctx.step("the script says 0.3 mm is a rule of thumb for engraving and emboss",
             "0.3" in text and re.search(r"rule of thumb", text, re.I) is not None)

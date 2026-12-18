"""tells.mjs: the print-piece tells (identical panels, web-button shapes, tight Kurdish lines) and the
logo sheet's photo tile."""
import json
import re
import subprocess

FIX = "tells"

# fixture -> the kinds of finding it must produce (an empty list: it must be left alone)
CASES = [
    ("three-panels.html", ["repeat"], "three identical black panels"),
    ("near-identical.html", ["repeat"], "three panels that differ by only 3 to 5 px"),
    ("varied.html", [], "one large box and two others that are 40 px or more smaller"),
    ("pill-button.html", ["button"], "a solid pill with two words"),
    ("poster-like.html", [], "a long headline and one plain block"),
    ("small-chips.html", [], "three identical little tags that cover almost none of the piece"),
    ("small-boxes.html", [], "three identical boxes that are big enough to count but cover about 3% of the piece"),
    ("plain-columns.html", [], "three identical columns of text with no box around them"),
    ("soft-box.html", [], "a solid box with small corners and two words"),
    ("long-pill.html", [], "a pill-shaped box that holds a whole sentence"),
    ("outline-pill.html", [], "a pill with an outline and no fill (a tag, not a solid button)"),
    ("kurdish-tight.html", ["kurdish-line-height"], "a Kurdish paragraph of several lines at line height 1.3"),
    ("kurdish-ok.html", [], "the same paragraph at line height 1.7"),
    ("kurdish-display.html", [], "one line of Kurdish display text at 1.1"),
    ("latin-tight.html", [], "a tight Latin paragraph (the line height rule is for Arabic script only)"),
]


def run(ctx):
    script = ctx.sd / "scripts" / "tells.mjs"
    ctx.step("scripts/tells.mjs exists", script.exists())
    if not ctx.can_render:
        ctx.skip("tells.mjs fixtures", "needs Node 22+ and Chrome or Chromium")
        ctx.skip("logo sheet photo tile renders", "needs Node 22+ and Chrome or Chromium")
    else:
        fix = ctx.root / "tests" / "fixtures" / FIX

        def tells(*args):
            # Kurdish text in the output: read it as UTF-8 whatever the PC's code page is
            return subprocess.run([ctx.node, str(script), *map(str, args)], capture_output=True, encoding="utf-8",
                                  errors="replace", timeout=120)

        for name, want, what in CASES:
            r = tells(fix / name, "--json")
            try:
                data = json.loads(r.stdout)
                kinds = sorted({f["kind"] for f in data["findings"]})
            except (ValueError, KeyError, TypeError):
                kinds = None
            code = 1 if want else 0
            ctx.step(f"tells.mjs on {name} ({what}): {'flags ' + ', '.join(want) if want else 'flags nothing'}",
                     kinds == sorted(want) and r.returncode == code, f"exit {r.returncode}\n{r.stdout}\n{r.stderr}")

        r = tells(fix / "three-panels.html", "--json")
        data = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        f = (data.get("findings") or [{}])[0]
        ctx.step("a finding says where it is, what is wrong and what to do",
                 all(isinstance(f.get(k), str) and f[k] for k in ("kind", "where", "message", "todo")) and f.get("confidence"),
                 r.stdout)
        ctx.step("the repeat finding counts its three boxes", f.get("count") == 3, r.stdout)
        r = tells(fix / "nested-panels.html", "--json")
        n = (json.loads(r.stdout)["findings"] or [{}])[0].get("count") if r.stdout.strip().startswith("{") else None
        ctx.step("a panel and the identical box inside it count as one panel, not two", n == 3, r.stdout)

        r = tells(fix / "three-panels.html")
        ctx.step("plain output names the problem, the boxes and a fix in words, with exit 1",
                 r.returncode == 1 and "identical" in r.stdout and "hero" in r.stdout and not r.stdout.lstrip().startswith("{"),
                 r.stdout + r.stderr)
        r = tells(fix / "poster-like.html")
        ctx.step("plain output for a clean piece says so, with exit 0",
                 r.returncode == 0 and "nothing" in r.stdout.lower(), r.stdout + r.stderr)

        r = tells(fix / "kurdish-tight.html")
        ctx.step("the Kurdish finding gives the line height it found and the range to use",
                 "1.3" in r.stdout and "1.55" in r.stdout and "1.85" in r.stdout, r.stdout + r.stderr)

        r = tells(fix / "poster-like.html", "--json")
        size = (json.loads(r.stdout).get("size") if r.stdout.strip().startswith("{") else "") or ""
        m = re.fullmatch(r"(\d+)x(\d+)", size)
        ctx.step(f"the piece size is read from the page's own @page (A3 is about 1123x1587, got {size})",
                 bool(m) and abs(int(m.group(1)) - 1123) <= 2 and abs(int(m.group(2)) - 1587) <= 2, r.stdout)
        r = tells(fix / "three-panels.html", "--json")
        ctx.step("with no @page the piece size is 1080x1350",
                 r.stdout.strip().startswith("{") and json.loads(r.stdout).get("size") == "1080x1350", r.stdout)
        r = tells(fix / "three-panels.html", "--json", "--size=500x640")
        ctx.step("--size sets the piece size",
                 r.stdout.strip().startswith("{") and json.loads(r.stdout).get("size") == "500x640", r.stdout + r.stderr)

        r = tells(fix / "no-such-page.html")
        ctx.step("a page that is not there gives exit 2 and a plain message",
                 r.returncode == 2 and r.stderr.strip() != "", r.stdout + r.stderr)
        bad = tells(fix / "three-panels.html", "--size=wide")
        ctx.step("a size that is not WIDTHxHEIGHT gives exit 2", bad.returncode == 2 and "WIDTHxHEIGHT" in bad.stderr,
                 bad.stdout + bad.stderr)

        # the logo sheet still renders with the photo tile in it
        for f in (ctx.root / "tests" / "fixtures").glob("*.svg"):
            (ctx.out / f.name).write_bytes(f.read_bytes())
        sheet = (ctx.sd / "assets" / "logo-sheet.html").read_text(encoding="utf-8")
        sheet = sheet.replace('  // "comp-1.png", "comp-2.png",', '  "comp-1.svg", "comp-2.svg",')
        (ctx.out / "sheet-photo.html").write_text(sheet, encoding="utf-8")
        r = subprocess.run([ctx.node, str(ctx.sd / "scripts" / "shoot.mjs"), "sheet-photo.html", "shots-photo",
                            "--sizes=1600x1200", "--full", "--name=photo"], cwd=ctx.out, capture_output=True, text=True,
                           timeout=180)
        pngs = list((ctx.out / "shots-photo").glob("photo-*.png"))
        ctx.step("the logo sheet with the photo tile renders", r.returncode == 0 and bool(pngs) and pngs[0].stat().st_size > 30_000,
                 r.stdout + r.stderr)
        # the page's own text, as the browser shows it: the tile must be on the page, not only in the file
        r = tells(ctx.out / "sheet-photo.html", "--json", "--dump-text")
        ctx.step("the rendered sheet shows the photo tile's label, once for each logo",
                 r.stdout.strip().startswith("{") and json.loads(r.stdout).get("text", "").count("stand-in photo") == 2,
                 r.stdout[-600:] + r.stderr)

    sheet_text = (ctx.sd / "assets" / "logo-sheet.html").read_text(encoding="utf-8")
    ctx.step("logo-sheet.html carries the busy-photo tile and a PHOTO setting that is empty by default",
             "On a busy photograph" in sheet_text and re.search(r'const PHOTO = ""', sheet_text) is not None
             and "feTurbulence" in sheet_text and "stand-in photo" in sheet_text)

#!/usr/bin/env python3
"""Tests for mshmsh-visual-design. Run from anywhere: python3 tests/run.py

1. SKILL.md: valid name and description, every file it points to exists.
2. Every "`file.md` section N" reference in the skill points at a real section.
3. deal.py deals five directions from five families for every kind, never one family twice, with
   unique ids and known asset needs.
4. recommend.py recommends the option only this client has that passes its tests, not the familiar
   one, and moves the page's Recommended mark; compare.html's options are JSON it can read.
5. ean13.py: check digits, wrong digits and sizes; the bars for a known number never change; random
   numbers drawn by the script decode back to the same number (when zxing-cpp and Pillow are installed).
6. The logo sheet, the pack mockup and a comparison page render in headless Chrome with the fixtures
   (when Node 22+ and Chrome are found).
7. Every tests/checks/*.py with a run(ctx) function: one file per feature.
"""
import importlib.util, json, os, pathlib, random, re, shutil, subprocess, sys, traceback, types

root = pathlib.Path(__file__).resolve().parent.parent
sd = root / "skills" / "mshmsh-visual-design"
out = root / "tests" / "out"
shutil.rmtree(out, ignore_errors=True)
out.mkdir(parents=True)
fails = []


def step(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)
        if detail:
            print(str(detail).strip()[-3000:])


def skip(name, why):
    print(f"skip {name} ({why})")


def load(name):
    spec = importlib.util.spec_from_file_location(name, sd / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def py(*args, cwd=None):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd or out, capture_output=True, text=True)


# 1. SKILL.md
skill = (sd / "SKILL.md").read_text(encoding="utf-8")
m = re.match(r'^---\nname: (.+)\ndescription: "(.*)"\n---\n', skill, re.S)
step("SKILL.md has name and description frontmatter", bool(m))
if m:
    name, desc = m.group(1).strip(), m.group(2).replace('\\"', '"')
    step("name is mshmsh-visual-design (lowercase, hyphens, 64 max)",
         name == "mshmsh-visual-design" and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64, name)
    step(f"description is at most 1,024 characters ({len(desc)}) with no angle brackets",
         len(desc) <= 1024 and "<" not in desc and ">" not in desc)
    step("description keeps the old name so it still triggers", "designa-xoshaka" in desc)
missing = []
for doc in ("SKILL.md", "README.md"):
    text = ((sd if doc == "SKILL.md" else root) / doc).read_text(encoding="utf-8")
    for p in set(re.findall(r"(?<![\w/])((?:references|scripts|assets)/[\w.\-]+\.(?:md|py|mjs|html))", text)):
        if not (sd / p).exists():
            missing.append(f"{doc}: {p}")
step("every file SKILL.md and README.md name exists", not missing, "\n".join(missing))

# 2. section references
heads = {f.name: {int(n) for n in re.findall(r"^## (\d+)\.", f.read_text(encoding="utf-8"), re.M)}
         for f in (sd / "references").glob("*.md")}
bad = []
for f in [sd / "SKILL.md", *(sd / "references").glob("*.md")]:
    for ref in re.finditer(r"`([\w\-]+\.md)` sections? ([\d, and]+)", f.read_text(encoding="utf-8")):
        target = ref.group(1)
        if target == "DESIGN.md":
            continue
        for n in map(int, re.findall(r"\d+", ref.group(2))):
            if n not in heads.get(target, set()):
                bad.append(f"{f.name}: {ref.group(0)}")
for f in (sd / "references").glob("*.md"):
    # A bare "section N" in a reference file means a section of that same file.
    text = f.read_text(encoding="utf-8")
    for ref in re.finditer(r"\bsections? (\d+(?:(?:, | and | to )\d+)*)", text):
        if re.search(r"\.md`?,? $", text[max(0, ref.start() - 40):ref.start()]):
            continue
        for n in map(int, re.findall(r"\d+", ref.group(1))):
            if n not in heads[f.name]:
                bad.append(f"{f.name}: {ref.group(0)} (in the same file)")
step("every section reference points at a real section", not bad, "\n".join(bad))

# 3. deal.py
deal = load("deal")
ids = [x["id"] for x in deal.D]
step(f"deal.py has {len(ids)} directions with unique ids", len(ids) == len(set(ids)))
unknown = [f'{x["id"]}: {n}' for x in deal.D for n in x["needs"] if n not in deal.HAVE]
step("every direction's needs are known assets", not unknown, "\n".join(unknown))
def dealt_families(text):
    return re.findall(r"^[A-E]\. .*\| ([\w-]+)\]$", text, re.M)


for kind in deal.KINDS:
    r = py(sd / "scripts" / "deal.py", "--kind", kind, "--no-history", "--seed", "7")
    fams = dealt_families(r.stdout)
    step(f"deal.py --kind {kind} deals 5 directions from 5 families",
         r.returncode == 0 and len(fams) == len(set(fams)) == 5, r.stdout + r.stderr)
r = py(sd / "scripts" / "deal.py", "--kind", "packaging", "--have", "", "--options", "5", "--no-history", "--seed", "7")
fams = dealt_families(r.stdout)
step("with 4 families left (packaging, no assets) deal.py deals 4 and says so, never a family twice",
     r.returncode == 0 and len(fams) == len(set(fams)) == 4 and "only 4 families" in r.stdout, r.stdout + r.stderr)
bad, runs = [], 0
for kind in deal.KINDS:
    for tone in (None, *deal.TONES):
        for have in (None, set(), {"photos"}, {"both-languages", "strong-name"}):
            for sector in (None, "bakery", "restaurant", "honey"):
                for seed in range(3):
                    hard = [x for x in deal.D if x["kind"] == kind and (have is None or deal.satisfied(x["needs"], have))]
                    fit = len({x["family"] for x in hard})
                    try:
                        prev, _ = deal.deal(kind, sector=sector, have=have, tone=tone, seed=seed + 50)
                        got, _ = deal.deal(kind, sector=sector, have=have, tone=tone, seed=seed,
                                           recent=[x["id"] for x in prev])
                    except Exception as e:
                        bad.append(f"{kind}: {e!r}")
                        break
                    fams = [x["family"] for x in got]
                    runs += 1
                    if len(fams) != len(set(fams)) or len(fams) != min(5, fit):
                        bad.append(f"{kind} tone={tone} have={have} sector={sector} seed={seed}: {fams} ({fit} families fit)")
                    first = [("sector", lambda x: sector in x["fits"] or "any" in x["fits"])] if sector else []
                    first += [("tone", lambda x: tone in x["tones"])] if tone and not sector else []
                    for label, ok in first:
                        want = min(5, len({x["family"] for x in hard if ok(x)}))
                        if sum(map(ok, got)) != want:
                            bad.append(f"{kind} tone={tone} sector={sector} seed={seed}: {sum(map(ok, got))} fit the {label}, {want} could")
step(f"{runs} filtered deals: never one family twice, never fewer than the families that fit, the trade and tone first",
     runs > 0 and not bad, "\n".join(bad[:10]))

# 4. recommend.py and the comparison page
rec = sd / "scripts" / "recommend.py"
template = (sd / "assets" / "compare.html").read_text(encoding="utf-8")
OPT = re.compile(r"const OPTIONS = (\[.*?\]);\s*/\* ===== end CONFIG", re.S)
m = OPT.search(template)
try:
    example = json.loads(m.group(1)) if m else []
except ValueError:
    example = []
step("compare.html's example OPTIONS are JSON, each with only, looksLike and fails",
     bool(example) and all({"only", "looksLike", "fails"} <= set(o) for o in example if o.get("id") != "0"))


def page(options, name, raw=None):
    p = out / name
    p.write_text(template[:m.start(1)] + (raw or json.dumps(options, ensure_ascii=False, indent=1)) + template[m.end(1):],
                 encoding="utf-8")
    return p


def marked(p):
    found = OPT.search(p.read_text(encoding="utf-8"))
    return [o["id"] for o in json.loads(found.group(1)) if o.get("recommended")] if found else None


# The 2026-12-18 bakery logo round, as its cards described the options, plus two more.
ROJ = [
    {"id": "A", "name": "Tandoor sun", "note": "The oven's mouth; a scored loaf rises in it like the sun.", "src": "a-primary.svg",
     "only": "the tandoor lit at 5 in the morning", "looksLike": "other sunrise logos: an arch with a half sun", "fails": []},
    {"id": "B", "name": "Rays from the ژ", "note": "No picture: the three dots of the ژ in ڕۆژ become rays.", "src": "b-primary.svg",
     "only": "the three dots of the ژ in its own name become the sun's rays", "looksLike": "", "fails": []},
    {"id": "C", "name": "Seal", "note": "A maker's ring: name, Erbil, 2008.", "src": "a-mark.svg",
     "only": "", "looksLike": "bakery seals and stamps", "fails": ["long sign: the ring gets lost"]},
    {"id": "D", "name": "Wheat ear", "note": "An ear of wheat beside the name.", "src": "b-mark.svg",
     "only": "", "looksLike": "the bakery category's wheat ear", "fails": []},
    {"id": "E", "name": "Kulêre stamp", "note": "The pattern pressed into their kulêre.", "src": "a-compact.svg",
     "only": "the pattern pressed into their kulêre", "looksLike": "", "fails": ["16 px: the pattern fills in"]},
]
if not m:
    step("compare.html still has its OPTIONS block and end CONFIG marker", False)
else:
    r = py(rec, page(ROJ, "roj.html"))
    step("a page with no Recommended mark fails the check", r.returncode == 1, r.stdout + r.stderr)
    p = page(ROJ, "roj.html")
    r = py(rec, p, "--write")
    step("recommend.py picks B, the idea only this name has, over A, which its card says looks like other sunrise logos",
         r.returncode == 0 and re.search(r"^Recommend B\b", r.stdout, re.M) and "sunrise" in r.stdout
         and marked(p) == ["B"] and py(rec, p).returncode == 0, r.stdout + r.stderr)
    p = page([dict(o, recommended=True) if o["id"] == "A" else o for o in ROJ], "roj-marked.html")
    r = py(rec, p)
    step("recommend.py fails when the page marks another option Recommended",
         r.returncode == 1 and re.search(r"^Recommend B\b", r.stdout, re.M),
         r.stdout + r.stderr)
    before = p.read_text(encoding="utf-8")
    r = py(rec, p, "--write")
    after = p.read_text(encoding="utf-8")
    a, b = OPT.search(before), OPT.search(after)
    step("--write moves the Recommended mark to B and leaves the rest of the page alone",
         r.returncode == 0 and marked(p) == ["B"] and bool(b)
         and after[:b.start(1)] == before[:a.start(1)] and after[b.end(1):] == before[a.end(1):], r.stdout + r.stderr)
    r = py(rec, page([dict(o, fails=["16 px: the dots merge"]) if o["id"] == "B" else o for o in ROJ], "roj-b-fails.html"), "--write")
    step("when the ownable option fails a test, the next one with something only theirs wins (A), and the failure is named",
         r.returncode == 0 and re.search(r"^Recommend A\b", r.stdout, re.M) and "16 px" in r.stdout, r.stdout + r.stderr)
    p = page([dict(ROJ[3], id="A", looksLike=""), dict(ROJ[0], id="B")], "roj-category.html")
    r = py(rec, p, "--write")
    step("something only theirs beats a category idea, even one that looks like nothing known",
         r.returncode == 0 and re.search(r"^Recommend B\b", r.stdout, re.M), r.stdout + r.stderr)
    r = py(rec, page([dict(o, fails=["16 px"]) for o in ROJ], "roj-all-fail.html"))
    step("recommend.py recommends nothing when every option fails a test", r.returncode == 1 and "Recommend " not in r.stdout,
         r.stdout + r.stderr)
    r = py(rec, page([{k: v for k, v in o.items() if not (o["id"] == "C" and k == "looksLike")} for o in ROJ], "roj-missing.html"))
    step("recommend.py refuses an option without its looksLike answer, and names it", r.returncode == 2 and "Option C" in r.stderr
         and "looksLike" in r.stderr, r.stdout + r.stderr)
    r = py(rec, page(ROJ[:3], "roj-three.html"), "--write")
    step("three options still get a pick, with a reminder that a direction round shows 4 or 5",
         r.returncode == 0 and re.search(r"^Recommend B\b", r.stdout, re.M) and "4 or 5" in r.stdout, r.stdout + r.stderr)
    p = page([{"id": "0", "name": "Current", "note": "The sign today.", "src": "comp-1.svg"}, *ROJ], "roj-current.html")
    r = py(rec, p, "--write")
    step("the current version (id 0) is shown but not ranked", r.returncode == 0 and re.search(r"^Recommend B\b", r.stdout, re.M)
         and marked(p) == ["B"], r.stdout + r.stderr)
    p = page([{"id": k, "name": f"{n}x", "note": "How big the Kurdish sits next to the English.", "src": "a-primary.svg",
               "only": "", "looksLike": "", "fails": []} for k, n in (("A", "1.06"), ("B", "1.12"), ("C", "1.20"))],
             "size-round.html")
    before = p.read_text(encoding="utf-8")
    r = py(rec, p, "--write")
    step("a round with nothing only theirs and nothing it looks like (a size) is left to a mark set by hand, not page order",
         r.returncode == 2 and "by hand" in r.stderr and "Recommend " not in r.stdout
         and p.read_text(encoding="utf-8") == before, r.stdout + r.stderr)
    r = py(rec, page([{"id": "A", "name": "One English line", "note": "", "src": "a-primary.svg"},
                      {"id": "B", "name": "Mirrored pair", "note": "", "src": "b-primary.svg"}], "lockup-round.html"))
    step("a page whose options answer none of the three is told to set the mark by hand, not to add empty answers",
         r.returncode == 2 and "by hand" in r.stderr and 'add "only"' not in r.stderr, r.stdout + r.stderr)
    js = ('[\n  // written by hand\n  { id: "A", name: \'Tandoor sun\', only: "the tandoor", looksLike: "sunrise logos", fails: [] },\n'
          '  { id: "B", name: "Rays", only: "the dots of the ژ", looksLike: \'\', fails: [], },\n]')
    p = page(None, "roj-js.html", raw=js)
    r = py(rec, p, "--write")
    step("recommend.py also reads options written as plain JavaScript (bare keys, comments, a trailing comma)",
         r.returncode == 0 and re.search(r"^Recommend B\b", r.stdout, re.M) and marked(p) == ["B"], r.stdout + r.stderr)

# 5. ean13.py
ean = sd / "scripts" / "ean13.py"
r = py(ean, "400638133393", "--out", "a.svg")
svg = (out / "a.svg").read_text(encoding="utf-8") if (out / "a.svg").exists() else ""
step("ean13.py adds the check digit to 12 digits", r.returncode == 0 and "4006381333931" in r.stdout, r.stdout + r.stderr)
step("ean13.py draws 37.29 x 25.93 mm at 100%", 'width="37.290mm"' in svg and 'height="25.930mm"' in svg)
r = py(ean, "4006381333932", "--check")
step("ean13.py refuses a wrong check digit", r.returncode == 1 and "4006381333931" in r.stderr, r.stdout + r.stderr)
r = py(ean, "4006381333931", "--mag", "60", "--check")
step("ean13.py refuses sizes outside 80 to 200%", r.returncode == 2, r.stdout + r.stderr)
r = py(ean, "4006381333931", "--mag", "80", "--check")
step("ean13.py gives GS1's 80% size (29.83 mm wide)", r.returncode == 0 and "29.83 x" in r.stdout, r.stdout)
e = load("ean13")
known = "10100011010100111010111101111010001001011001101010100001010000101000010111010010000101100110101"
step("the bars for 4006381333931 match the verified pattern", e.modules("4006381333931") == known)
try:
    import zxingcpp
    from PIL import Image, ImageDraw
except ImportError:
    skip("random numbers decode back", "pip install zxing-cpp pillow to run it")
else:
    rng, wrong = random.Random(13), []
    for _ in range(30):
        first12 = "".join(rng.choice("0123456789") for _ in range(12))
        code = first12 + str(e.check_digit(first12))
        bits, unit = e.modules(code), 4
        img = Image.new("L", ((11 + 95 + 7) * unit, 300), 255)
        draw = ImageDraw.Draw(img)
        for i, b in enumerate(bits):
            if b == "1":
                draw.rectangle([(11 + i) * unit, 20, (12 + i) * unit - 1, 280], fill=0)
        got = [res.text for res in zxingcpp.read_barcodes(img)]
        if code not in got:
            wrong.append(f"{code} read as {got}")
    step("30 random numbers decode back to themselves", not wrong, "\n".join(wrong))

# 6. preview pages
node = shutil.which("node")
version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout if node else ""
env = os.environ
chrome = any(pathlib.Path(p).exists() for p in (
    env.get("CHROME_PATH", ""), "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium", "/usr/bin/chromium-browser", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    *(f"{env.get(v, '')}\\{rel}" for v in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData") if env.get(v)
      for rel in ("Google\\Chrome\\Application\\chrome.exe", "Microsoft\\Edge\\Application\\msedge.exe"))) if p)
can_render = bool(node and int(re.sub(r"\D", "", version.split(".")[0]) or 0) >= 22 and chrome)
if not can_render:
    skip("preview pages render", "needs Node 22+ and Chrome or Chromium")
else:
    for f in (root / "tests" / "fixtures").glob("*.svg"):
        shutil.copy(f, out / f.name)
    sheet = (sd / "assets" / "logo-sheet.html").read_text(encoding="utf-8")
    sheet = sheet.replace('  // "comp-1.png", "comp-2.png",', '  "comp-1.svg", "comp-2.svg",')
    (out / "sheet.html").write_text(sheet, encoding="utf-8")
    mock = (sd / "assets" / "pack-mockup.html").read_text(encoding="utf-8")
    for n in ("box-front", "box-side", "box-top", "box-back", "jar-label"):
        mock = mock.replace(f"{n}.png", f"{n}.svg")
    (out / "mockup.html").write_text(mock, encoding="utf-8")
    shoot = sd / "scripts" / "shoot.mjs"
    for html, size, name in (("sheet.html", "1600x1200", "logo"), ("mockup.html", "1200x900", "pack"),
                             ("roj.html", "1600x1000", "compare")):
        r = subprocess.run([node, str(shoot), html, "shots", f"--sizes={size}", "--full", f"--name={name}"],
                           cwd=out, capture_output=True, text=True, timeout=180)
        pngs = list((out / "shots").glob(f"{name}-*.png"))
        big = pngs and pngs[0].stat().st_size > 30_000
        step(f"{html} renders ({pngs[0].stat().st_size // 1024 if pngs else 0} KB)", r.returncode == 0 and big, r.stdout + r.stderr)

# 7. Further checks: every tests/checks/*.py that defines run(ctx). One file per feature, so features
# built side by side never edit the same lines. ctx has root, sd (the skill folder), out, step, skip, py,
# load, node, chrome and can_render (Node 22+ and a browser were found).
ctx = types.SimpleNamespace(root=root, sd=sd, out=out, step=step, skip=skip, py=py, load=load,
                            node=node, chrome=chrome, can_render=can_render)
for f in sorted((root / "tests" / "checks").glob("*.py")):
    try:
        spec = importlib.util.spec_from_file_location(f"check_{f.stem}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.run(ctx)
    except Exception:
        step(f"tests/checks/{f.name} runs", False, traceback.format_exc())

print()
if fails:
    print(f"{len(fails)} failed: " + "; ".join(fails))
    sys.exit(1)
print("All checks passed.")

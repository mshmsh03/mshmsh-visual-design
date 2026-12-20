"""palette.py: an even OKLCH ramp of a colour, and the nearest step that reaches a contrast. Measured:
the OKLab conversion against Ottosson's published values, a ramp of two bright colours with no channel
clipped and the hue kept, lightness falling at every step, the contrast of each step as claimed, the
`pair` colour really having the contrast it says (and being the nearest one that does), a bad input
meeting a plain error, and the docs telling the designer when to run it."""
import json
import re

WHITE, BLACK = "#FFFFFF", "#000000"


def hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def run(ctx):
    script = ctx.sd / "scripts" / "palette.py"
    if not script.exists():
        ctx.step("scripts/palette.py exists", False, f"{script} is missing")
        return
    pal = ctx.load("palette")
    con = ctx.load("contrast")

    def cli(*args):
        r = ctx.py(script, *args)
        return r, r.stdout + r.stderr

    def as_json(*args):
        r, o = cli(*args, "--json")
        try:
            return r, json.loads(r.stdout), o
        except ValueError:
            return r, None, o

    # 1. The OKLab maths, against the values Ottosson publishes (XYZ in) and the ones CSS Color 4 gives (sRGB in).
    def close(got, want, tol=0.0006):
        return all(abs(g - w) <= tol for g, w in zip(got, want))

    xyz_cases = [("XYZ white (0.950, 1, 1.089)", (0.950, 1.0, 1.089), (1.000, 0.000, 0.000)),
                 ("XYZ (1, 0, 0)", (1.0, 0.0, 0.0), (0.450, 1.236, -0.019)),
                 ("XYZ (0, 1, 0)", (0.0, 1.0, 0.0), (0.922, -0.671, 0.263)),
                 ("XYZ (0, 0, 1)", (0.0, 0.0, 1.0), (0.153, -1.415, -0.449))]
    bad = [f"{name}: got {tuple(round(v, 4) for v in pal.xyz_to_oklab(*xyz))}, published {want}"
           for name, xyz, want in xyz_cases if not close(pal.xyz_to_oklab(*xyz), want, 0.0011)]
    ctx.step("OKLab from XYZ matches the four values Ottosson publishes, to 3 decimals", not bad, "\n".join(bad))
    srgb_cases = [("white", (255, 255, 255), (1.000, 0.000, 0.000)), ("black", (0, 0, 0), (0.000, 0.000, 0.000)),
                  ("red", (255, 0, 0), (0.628, 0.225, 0.126)), ("green", (0, 255, 0), (0.866, -0.234, 0.179)),
                  ("blue", (0, 0, 255), (0.452, -0.032, -0.312))]
    bad = [f"{name}: got {tuple(round(v, 4) for v in pal.srgb_to_oklab(rgb))}, expected {want}"
           for name, rgb, want in srgb_cases if not close(pal.srgb_to_oklab(rgb), want, 0.0011)]
    ctx.step("OKLab from sRGB white, black, red, green and blue matches the published values, to 3 decimals",
             not bad, "\n".join(bad))
    lch = {n: pal.srgb_to_oklch(rgb) for n, rgb, _ in srgb_cases}
    ctx.step("OKLCH hue of the sRGB red, green and blue: 29.2, 142.5, 264.1 degrees",
             all(abs(lch[n][2] - h) < 0.1 for n, h in (("red", 29.23), ("green", 142.50), ("blue", 264.05))), str(lch))
    bad = []
    for r in range(0, 256, 15):
        for g in range(0, 256, 15):
            for b in range(0, 256, 15):
                back = pal.oklab_to_hex(*pal.srgb_to_oklab((r, g, b)))
                if back != "#%02X%02X%02X" % (r, g, b):
                    bad.append(f"{(r, g, b)} came back as {back}")
    ctx.step(f"{17 ** 3} colours go to OKLab and back to the same hex", not bad, "\n".join(bad[:5]))

    # 2. Ramps.
    for label, colour in (("a deep orange", "#C2410C"), ("a bright orange", "#FF6A00"), ("pure blue", "#0000FF")):
        r, d, o = as_json("ramp", colour)
        ctx.step(f"ramp of {label} ({colour}): exit 0, JSON with 11 steps from 50 to 950",
                 r.returncode == 0 and d is not None
                 and [s["step"] for s in d["steps"]] == [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950], o)
        if d is None or len(d.get("steps", [])) != 11:
            continue
        want_l, want_c, want_h = pal.srgb_to_oklch(con.parse(colour))
        steps = d["steps"]
        bad = []
        for s in steps:
            ch = s["oklch"]
            lin = pal.oklab_to_linear(*pal.oklch_to_oklab(ch["l"], ch["c"], ch["h"]))
            if min(lin) < -1e-4 or max(lin) > 1 + 1e-4:
                bad.append(f"step {s['step']}: linear channels {tuple(round(v, 4) for v in lin)} are outside sRGB")
            seen = pal.srgb_to_oklab(con.parse(s["hex"]))
            planned = pal.oklch_to_oklab(ch["l"], ch["c"], ch["h"])
            gap = sum((x - y) ** 2 for x, y in zip(seen, planned)) ** 0.5
            if gap > 0.004:
                bad.append(f"step {s['step']}: {s['hex']} is {gap:.4f} away from the colour it claims (a clipped channel?)")
        ctx.step(f"ramp of {label}: no channel clipped (every step fits sRGB and its hex is the colour it says)",
                 not bad, "\n".join(bad))
        reduced = [s for s in steps if s["chroma_reduced"]]
        whole = [s for s in steps if not s["chroma_reduced"]]
        honest = all((s["oklch"]["c"] < want_c - 0.0009) == s["chroma_reduced"] for s in steps) and all(
            abs(s["oklch"]["c"] - want_c) < 0.0009 for s in whole)
        ctx.step(f"ramp of {label}: a step is marked brought down exactly when its chroma is below the colour's",
                 honest and d.get("reduced_steps") == [s["step"] for s in reduced], json.dumps(steps)[:800])
        bad = []
        for s in whole:
            h = pal.srgb_to_oklch(con.parse(s["hex"]))[2]
            if hue_gap(h, want_h) > 2:
                bad.append(f"step {s['step']}: hue {h:.1f} against {want_h:.1f}")
        ctx.step(f"ramp of {label}: hue within 2 degrees at the {len(whole)} steps not brought down",
                 not bad and (len(whole) > 0 or colour != "#C2410C"), "\n".join(bad))   # a bright colour fits at one lightness only; the deep orange must keep 3 steps whole
        bad = []
        for s in reduced:
            lch_step = pal.srgb_to_oklch(con.parse(s["hex"]))
            if lch_step[1] >= 0.03 and hue_gap(lch_step[2], want_h) > 3:
                bad.append(f"step {s['step']}: hue {lch_step[2]:.1f} against {want_h:.1f}")
        ctx.step(f"ramp of {label}: the steps brought down keep the hue too (within 3 degrees where the chroma is 0.03 or more)",
                 not bad, "\n".join(bad))
        ls = [s["oklch"]["l"] for s in steps]
        hex_ls = [pal.srgb_to_oklab(con.parse(s["hex"]))[0] for s in steps]
        gaps = [a - b for a, b in zip(ls, ls[1:])]
        ctx.step(f"ramp of {label}: lightness falls at every step, evenly (step to step within 0.002 of each other), "
                 "from a near-white step 50 (0.95 or more) to a near-black step 950 (0.20 or less)",
                 all(g > 0.05 for g in gaps) and max(gaps) - min(gaps) < 0.002 and ls[0] >= 0.95 and ls[-1] <= 0.20
                 and all(a > b for a, b in zip(hex_ls, hex_ls[1:])), f"{ls}\n{hex_ls}")
        bad = []
        for s in steps:
            for key, ground in (("on_white", WHITE), ("on_black", BLACK)):
                want = con.ratio(s["hex"], ground)
                if abs(s[key] - want) > 0.011:
                    bad.append(f"step {s['step']} {key}: says {s[key]}, contrast.py says {want:.3f}")
        ctx.step(f"ramp of {label}: the contrast on white and on black of every step is what contrast.py measures",
                 not bad, "\n".join(bad))
        near = min(steps, key=lambda s: abs(s["oklch"]["l"] - want_l))["step"]
        ctx.step(f"ramp of {label}: it names the step closest to the colour ({near})", d.get("closest_step") == near,
                 str(d.get("closest_step")))

    r, o = cli("ramp", "#C2410C")
    rows = [l for l in o.splitlines() if re.match(r"\s*\d+\s+#[0-9A-F]{6}\b", l)]
    ctx.step("ramp, as text: 11 rows with the step, hex, OKLCH and both contrasts, and a line naming the steps brought down",
             r.returncode == 0 and len(rows) == 11 and "brought down" in o and "on white" in o and "on black" in o, o)
    r, o = cli("ramp", "#808080")
    ctx.step("a grey ramps to 11 greys, no chroma added and none brought down",
             r.returncode == 0 and "brought down" in o and "none" in o.lower(), o)

    # 3. pair
    def pair_case(colour, ground):
        r, d, o = as_json("pair", colour, "--on", ground)
        return r, d, o

    r, d, o = pair_case("#C2410C", "#FFF8F0")
    ctx.step("pair #C2410C on #FFF8F0: exit 0 and a JSON answer for 4.5 and for 3",
             r.returncode == 0 and d is not None and [t["target"] for t in d["targets"]] == [4.5, 3.0], o)
    if d is not None:
        ctx.step("#C2410C on #FFF8F0 already reaches 4.5:1 and 3:1, and the answer says so with the measured ratio",
                 all(x["as_is"]["passes"] and abs(x["as_is"]["ratio"] - con.ratio("#C2410C", "#FFF8F0")) < 0.011
                     for x in d["targets"]), json.dumps(d)[:600])

    r, d, o = pair_case("#C2410C", "#808080")
    ctx.step("pair #C2410C on #808080: exit 0 and a JSON answer", r.returncode == 0 and d is not None, o)
    if d is not None:
        want_l, want_c, want_h = pal.srgb_to_oklch(con.parse("#C2410C"))
        by = {t["target"]: t for t in d["targets"]}
        bad = []
        found = 0
        for target, t in by.items():
            ctx.step(f"#C2410C on #808080, {target}:1: the colour as it is does not pass, and the answer says so",
                     not t["as_is"]["passes"] and abs(t["as_is"]["ratio"] - con.ratio("#C2410C", "#808080")) < 0.011,
                     json.dumps(t))
            for way in ("darker", "lighter"):
                c = t[way]
                if c is None:
                    continue
                found += 1
                ratio = con.ratio(c["hex"], "#808080")
                if ratio < target:
                    bad.append(f"{target} {way}: {c['hex']} measures {ratio:.3f}, under the target")
                if abs(c["ratio"] - ratio) > 0.011:
                    bad.append(f"{target} {way}: says {c['ratio']}, contrast.py says {ratio:.3f}")
                got = pal.srgb_to_oklch(con.parse(c["hex"]))
                if hue_gap(got[2], want_h) > 2:
                    bad.append(f"{target} {way}: hue {got[2]:.1f} against {want_h:.1f}")
                if (way == "darker") != (got[0] < want_l):
                    bad.append(f"{target} {way}: lightness {got[0]:.3f} against {want_l:.3f}")
                # nearest: one notch of lightness toward the colour must fall short.
                sign = 1 if way == "darker" else -1
                step_back, _ = pal.colour_at(c["oklch"]["l"] + sign * 0.002, want_c, want_h)
                if con.ratio(step_back, "#808080") >= target and abs(c["oklch"]["l"] - want_l) > 0.0021:
                    bad.append(f"{target} {way}: {step_back}, a notch nearer the colour, passes too, so {c['hex']} is not the nearest")
        ctx.step("#C2410C on #808080: every colour given has the contrast it claims, the same hue, the right side of the colour, "
                 "and is the nearest that passes", found >= 3 and not bad, "\n".join(bad) or f"only {found} found")
        ctx.step("#C2410C on #808080: 3:1 has a darker and a lighter colour; 4.5:1 has only a darker one (none can be that much lighter), and says null",
                 by[3.0]["darker"] and by[3.0]["lighter"] and by[4.5]["darker"] and by[4.5]["lighter"] is None, json.dumps(d)[:900])
        ctx.step("... the darker 3:1 colour sits nearer the colour than the darker 4.5:1 one",
                 by[3.0]["darker"]["oklch"]["l"] > by[4.5]["darker"]["oklch"]["l"])
    r, o = cli("pair", "#C2410C", "--on", "#808080")
    ctx.step("pair, as text: names the darker and the lighter colour for 3:1, only the darker for 4.5:1, with hex, OKLCH and ratio",
             r.returncode == 0 and "4.5" in o and "3:1" in o and "darker" in o and "lighter" in o
             and len(re.findall(r"#[0-9A-F]{6}", o)) >= 5 and "no lighter" in o.lower(), o)
    r, d, o = pair_case("#E8E4DC", "#FFF8F0")
    ctx.step("a pale colour on a pale ground: no lighter colour reaches 4.5:1 and the answer gives the darker one",
             r.returncode == 0 and d is not None and not d["targets"][0]["as_is"]["passes"]
             and d["targets"][0]["lighter"] is None and d["targets"][0]["darker"] is not None
             and con.ratio(d["targets"][0]["darker"]["hex"], "#FFF8F0") >= 4.5, o)

    # 4. Bad input: a plain error, not a traceback.
    for args, what in ((("ramp", "notacolour"), "a word for a colour"), (("ramp", "#12"), "a short hex"),
                       (("ramp", "rgb(300, 0, 0)"), "a channel over 255"), (("ramp", ""), "an empty colour"),
                       (("pair", "#C2410C", "--on", "cream"), "a bad ground"), (("pair", "grape", "--on", "#FFFFFF"), "a bad colour"),
                       (("pair", "#C2410C"), "no ground"), (("ramp",), "no colour"), (("bloom", "#C2410C"), "a command that does not exist"),
                       ((), "nothing at all")):
        r, o = cli(*args)
        ctx.step(f"{what}: exit 2, a plain message, no traceback",
                 r.returncode == 2 and "Traceback" not in o and len(o.strip()) > 10 and (r.stdout.strip() == "" or not args), o)
    for args in (("ramp", "notacolour"), ("pair", "#C2410C", "--on", "cream")):
        r, o = cli(*args, "--json")
        ctx.step(f"{' '.join(args)} --json: the error is plain text on stderr, stdout stays empty",
                 r.returncode == 2 and r.stdout == "" and "Traceback" not in o and "colour" in r.stderr.lower(), o)

    # 5. The docs say when to run it.
    skill = (ctx.sd / "SKILL.md").read_text(encoding="utf-8")
    line = next((l for l in skill.splitlines() if "`scripts/palette.py" in l), "")
    ctx.step("SKILL.md lists scripts/palette.py with ramp, pair and --json", all(w in line for w in ("ramp", "pair", "--json")), line)
    readme = (ctx.root / "README.md").read_text(encoding="utf-8")
    ctx.step("README has a row for palette.py", "| `skills/mshmsh-visual-design/scripts/palette.py`" in readme)
    refs = ctx.sd / "references"
    for name in ("craft.md", "directions.md", "choices.md", "identity.md", "resources.md"):
        text = (refs / name).read_text(encoding="utf-8")
        ctx.step(f"{name} says when to run palette.py", "palette.py" in text)
    craft = (refs / "craft.md").read_text(encoding="utf-8")
    ctx.step("craft.md's contrast paragraph sends a failing pair to palette.py pair",
             "palette.py pair" in next((l for l in craft.splitlines() if l.startswith("**Contrast**")), ""))
    log = (ctx.root / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = next((e for e in log.split("\n## ") if e.startswith("3.5.0 (2026-12-20)")), "")
    ctx.step("CHANGELOG.md has an entry dated 2026-12-20 that tells about palette.py, the ramp and pair",
             "palette.py" in entry and "ramp" in entry and "pair" in entry, entry[:200])
    ctx.step("... and it sits above the 3.4.0 entry", "## 3.5.0 (2026-12-20)" in log and log.index("## 3.5.0") < log.index("## 3.4.0"))

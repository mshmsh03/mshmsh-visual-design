"""Task 2: paper-aware colour. `cmyk.py colours|swatches --paper coated|uncoated` (default coated).
Uncoated uses the research's numbers: PSO Uncoated v3 (FOGRA52, printing condition 5): tone value increase
22%, total ink 300%, black at most 96%. The report names the paper, says uncoated prints duller, and warns
when a colour needs more ink than the paper takes. print.md carries the finishing minimums, marked secondary."""
import json, re


def run(ctx):
    cmyk = ctx.sd / "scripts" / "cmyk.py"
    m = ctx.load("cmyk")

    def say(*a):
        r = ctx.py(cmyk, *a)
        return r, r.stdout + r.stderr

    # ---- the model: the numbers from the research ------------------------------------------------------
    tvi = getattr(m, "tone_gain_at_50", None)
    if tvi is None:
        ctx.step("cmyk.py has tone_gain_at_50(paper) (the model's tint gain, in percent, for checking it)", False)
    else:
        c, u = tvi("coated"), tvi("uncoated")
        ctx.step("model: coated gain at a 50%% tint stays about 16%% (%.1f)" % c, 14.5 <= c <= 17.5, c)
        ctx.step("model: uncoated gain at a 50%% tint is about 22%% (%.1f), the PSO Uncoated figure" % u, 20.5 <= u <= 23.5, u)

    # black above 96% does nothing on uncoated paper, and a near-black colour never asks for it
    if hasattr(m, "use_paper"):
        try:
            m.use_paper("uncoated")
            same = m.press_rel(0, 0, 0, 1.0) == m.press_rel(0, 0, 0, 0.96)
            dark = m.rgb_to_cmyk((2, 2, 6))
            m.use_paper("coated")
            diff = m.press_rel(0, 0, 0, 1.0) != m.press_rel(0, 0, 0, 0.96)
        finally:
            m.use_paper("coated")
        ctx.step("model: on uncoated paper black above 96% prints no darker, on coated it does; a near-black colour stays at 96% or less",
                 same and diff and dark[3] <= 96, "%s %s %s" % (same, diff, dark))

    # ---- the colour report -----------------------------------------------------------------------------
    r0, o0 = say("colours", "#E85D04")
    r1, o1 = say("colours", "#E85D04", "--paper", "coated")
    ctx.step("--paper coated is the same as no --paper, and the report names the paper (coated)",
             r0.returncode == 0 and o0 == o1 and "coated paper" in o0.lower(), o0 + o1)
    r2, o2 = say("colours", "#E85D04", "--paper", "uncoated")
    low = o2.lower()
    ctx.step("--paper uncoated names the paper and says uncoated prints duller",
             r2.returncode == 0 and "uncoated" in low and re.search(r"prints duller", low) is not None, o2)
    ctx.step("--paper uncoated says what the model counts: 22% dot gain, 96% black, 300% ink",
             all(k in o2 for k in ("22%", "96%", "300%")), o2)
    ctx.step("the uncoated numbers differ from the coated ones (more gain, so less ink for the same colour)", o2 != o0, o0 + o2)
    ctx.step("the coated report does not say 'duller' (that is the uncoated warning)", "duller" not in o0.lower(), o0)
    r3, o3 = say("colours", "#E85D04", "#1F2A5A", "--paper", "uncoated", "--json")
    try:
        d = json.loads(r3.stdout)
    except ValueError:
        d = {}
    cols = d.get("colours", [])
    ctx.step("--json says the paper, and each colour has its total ink",
             d.get("paper") == "uncoated" and len(cols) == 2 and all("total_ink" in x for x in cols), o3)
    ctx.step("uncoated: no colour is built with more than 300% ink, and black ink stays at 96% or less (dark colours)",
             bool(cols) and all(x["total_ink"] <= 300 and x["cmyk"][3] <= 96 for x in cols), o3)
    r4, o4 = say("colours", "#000000", "--paper", "uncoated")
    ctx.step("uncoated: black text stays K only, and the report says a solid black area tops out at 96%",
             "0 0 0 100" in o4 and "96%" in o4, o4)
    r5, o5 = say("colours", "#E85D04", "--paper", "glossy")
    ctx.step("an unknown paper exits 2 and names the two choices", r5.returncode == 2 and "coated" in o5 and "uncoated" in o5, o5)

    # ---- the ink limit ---------------------------------------------------------------------------------
    r, o = say("colours", "cmyk:100,100,100,100")
    ctx.step("a colour given as CMYK (cmyk:C,M,Y,K) is read, its total ink is 400%, and it is warned about for the 300% limit",
             r.returncode == 0 and "400%" in o and re.search(r"more than|over|too much", o, re.I) and "300%" in o, o)
    r, o = say("colours", "cmyk:100,100,100,100", "--paper", "uncoated")
    ctx.step("... the same warning on uncoated paper", "400%" in o and "300%" in o and re.search(r"more than|over|too much", o, re.I), o)
    r, o = say("colours", "cmyk:60,40,40,100", "--paper", "uncoated")
    ctx.step("the usual rich black C60 M40 Y40 K100 (240%) gets no ink warning, and uncoated says K is above 96%",
             "240%" in o and not re.search(r"more than 300|too much", o, re.I) and "96%" in o, o)
    r, o = say("colours", "cmyk:60,40,40,100")
    ctx.step("on coated paper that rich black is fine and has no 96% remark", "240%" in o and "96%" not in o, o)
    r, o = say("colours", "cmyk:10,20,30")
    ctx.step("cmyk: with three numbers exits 2 and says what is expected", r.returncode == 2 and "C,M,Y,K" in o, o)
    # a hex colour that needs more ink than the paper takes is named (the screen colour cannot be reached)
    r, o = say("colours", "#0A0A28", "#0B1F4B", "#05050F")
    ctx.step("hex colours never come out over 300% ink", all(int(x) <= 300 for x in re.findall(r"total ink (\d+)%", o)) and r.returncode == 0, o)

    # ---- swatches --------------------------------------------------------------------------------------
    sw = ctx.out / "paper-sw.svg"
    r, o = say("swatches", "#E85D04", "--paper", "uncoated", "--out", str(sw))
    s = sw.read_text(encoding="utf-8") if sw.exists() else ""
    ctx.step("swatches --paper uncoated says uncoated on the strip", r.returncode == 0 and "uncoated" in s.lower(), o)

    # ---- print.md: finishing minimums and the paper facts, with sources and honest marks ----------------
    pm = (ctx.sd / "references" / "print.md").read_text(encoding="utf-8")
    ctx.step("print.md names PSO Uncoated v3 (FOGRA52) with 22%, 96% and 300% and the ICC registry address in one bullet",
             re.search(r"^(?=[^\n]*22%)(?=[^\n]*96%)(?=[^\n]*300%)(?=[^\n]*registry\.color\.org)[^\n]*PSO Uncoated v3 \(FOGRA52", pm, re.M) is not None, "")
    ctx.step("print.md gives the foil and spot UV minimums (0.8 mm line, 8 to 10 pt type) and marks them secondary",
             re.search(r"Foil, spot UV and emboss\.[^\n]*secondary[^\n]*0\.8 mm[^\n]*8 to 10 pt", pm) is not None, "")
    ctx.step("print.md says foil, spot UV and emboss go on their own spot layer, solid vector, overprint, and keep off the trim",
             re.search(r"spot", pm) and re.search(r"overprint", pm) and re.search(r"1\.5 to 3 mm", pm), "")
    ctx.step("print.md says foil must not cover CMYK text that has to show", re.search(r"foil[^.\n]*(cover|on top of)", pm, re.I) is not None, "")

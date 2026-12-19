"""Task 4: picture resolution by size and viewing distance. `handoff.py ppi --px WxH --mm WxH --distance M`
gives the effective ppi and a verdict: about 300 for things held in the hand, about 150 at a metre,
100 to 150 for posters seen from 1.5 to 3 m, 50 to 100 from 6 m (HP large-format guide; secondary)."""
import json, re


def run(ctx):
    hp = ctx.sd / "scripts" / "handoff.py"

    def say(*a):
        r = ctx.py(hp, "ppi", *a)
        return r, r.stdout + r.stderr

    # the research's own example: a 12 MP phone photo on an A1 poster seen from 2 m
    r, o = say("--px", "4000x3000", "--mm", "841x594", "--distance", "2")
    ctx.step("A1 landscape (841 x 594 mm) from a 4000 x 3000 photo: about 121 ppi, and it is enough at 2 m",
             r.returncode == 0 and re.search(r"\b121\b", o) and re.search(r"enough|fine|good", o, re.I)
             and not re.search(r"too low", o, re.I), o)
    ctx.step("... and it says the target for 1.5 to 3 m is 100 to 150 ppi", "100 to 150" in o, o)
    r, o = say("--px", "4000x3000", "--mm", "841x594", "--distance", "0.4")
    ctx.step("the same photo held in the hand (0.4 m) is too low: it needs 300 ppi, and the message says how many pixels", r.returncode == 0 and re.search(r"too low", o, re.I)
             and "300" in o and re.search(r"\d{4,5} x \d{4,5}", o), o)
    r, o = say("--px", "4000x3000", "--mm", "841x594", "--distance", "1")
    ctx.step("the same photo at 1 m (about 150 wanted): a little soft, not a refusal",
             r.returncode == 0 and re.search(r"soft", o, re.I) and not re.search(r"too low", o, re.I), o)
    r, o = say("--px", "1000x650", "--mm", "85x55", "--distance", "0.4")
    ctx.step("a 1000 x 650 picture on an 85 x 55 mm card (299 ppi) is enough in the hand", r.returncode == 0 and "299" in o
             and re.search(r"enough|fine|good", o, re.I) and not re.search(r"too low|soft", o, re.I), o)
    r, o = say("--px", "600x400", "--mm", "85x55", "--distance", "0.4")
    ctx.step("a 600 x 400 picture on the same card (about 179 ppi) is too low", r.returncode == 0 and re.search(r"too low", o, re.I) is not None, o)
    r, o = say("--px", "2000x1000", "--mm", "3000x1500", "--distance", "6")
    ctx.step("a banner seen from 6 m wants 50 to 100 ppi: 2000 px over 3 m is 17 ppi, too low",
             "50 to 100" in o and re.search(r"too low", o, re.I), o)
    r, o = say("--px", "6000x3000", "--mm", "3000x1500", "--distance", "6")
    ctx.step("... and 6000 px over 3 m (51 ppi) is enough from 6 m", re.search(r"enough|fine|good", o, re.I) and not re.search(r"too low", o, re.I), o)
    r, o = say("--px", "3000x4000", "--mm", "594x841", "--distance", "2")
    ctx.step("the smaller of the two directions counts (a portrait picture on a portrait sheet gives the same 121 ppi)", re.search(r"\b121\b", o) is not None, o)
    r, o = say("--px", "4000x3000", "--mm", "841x594", "--distance", "2", "--json")
    try:
        d = json.loads(r.stdout)
    except ValueError:
        d = {}
    ctx.step("--json parses: ppi, need_ppi, verdict (ok, soft, low), max_mm_at_need",
             r.returncode == 0 and all(k in d for k in ("ppi", "need_ppi", "verdict", "max_mm_at_need"))
             and abs(d.get("ppi", 0) - 120.8) < 0.3 and d.get("verdict") == "ok", o)
    r, o = say("--px", "4000x3000", "--mm", "841x594")
    ctx.step("no --distance: exit 2, and it asks how far away the print is seen from, in metres", r.returncode == 2 and "metres" in o.lower(), o)
    for bad in (("--px", "0x3000", "--mm", "841x594", "--distance", "2"), ("--px", "4000", "--mm", "841x594", "--distance", "2"),
                ("--px", "4000x3000", "--mm", "841x594", "--distance", "-1"), ("--px", "4000x3000", "--mm", "0x5", "--distance", "2")):
        r, o = say(*bad)
        ctx.step("bad numbers %s exit 2 with a plain message" % " ".join(bad[:4]), r.returncode == 2 and o.strip() != "", o)

    pm = (ctx.sd / "references" / "print.md").read_text(encoding="utf-8")
    ctx.step("print.md gives the resolution by distance (300 in the hand, 150 at 1 m, 100 to 150 at 1.5 to 3 m, 50 to 100 from 6 m) and the HP source, marked secondary",
             all(k in pm for k in ("300 ppi", "150 ppi", "100 to 150", "50 to 100", "hp.com")) and "secondary" in pm.lower(), "")
    ctx.step("print.md points to `handoff.py ppi` and no longer says 300 dpi for everything",
             "handoff.py ppi" in pm and "**Images:** 300 dpi at final size." not in pm, "")
    craft = (ctx.sd / "references" / "craft.md").read_text(encoding="utf-8")
    ctx.step("craft.md no longer says 300 dpi for every picture: it gives the distance rule and points to print.md section 3",
             "Print pictures at 300 dpi at their placed size" not in craft and "print.md` section 3" in craft and "handoff.py ppi" in craft, "")

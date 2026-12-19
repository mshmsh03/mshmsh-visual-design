"""deal.py: graphic and print deals keep at least one card built on a local visual source
(research_gd.md section 11, item 4), the families stay different, and other kinds do not move."""
import re

LOCAL_WORDS = ("sign", "kilim", "carpet", "istikan", "tea glass", "cinema", "wrestling", "receipt", "ledger",
               "textile", "dress")
# Deals taken before the change (seed, kind) on 3.4.0: the identity and packaging lists must not move.
IDENTITY = {
    1: ["type-system", "monogram", "bilingual-lockup", "mascot", "motif-mark"],
    7: ["monogram", "motif-mark", "letter-symbol", "bilingual-lockup", "custom-letter-wordmark"],
    42: ["bilingual-lockup", "motif-mark", "their-object", "monogram", "mascot"],
}


def run(ctx):
    deal = ctx.load("deal")
    local = {k: [x for x in deal.D if x["kind"] == k and x.get("local")] for k in ("graphic", "print")}
    for k in ("graphic", "print"):
        ctx.step(f"deal.py has at least 4 {k} directions built on a local source (field 'local')",
                 len(local[k]) >= 4, f"{len(local[k])} found")

    # every local card is written in the same shape as the others, and says what makes it pastiche
    bad = []
    for k in local:
        for x in local[k]:
            for f in ("what", "subject", "layout", "watch", "rtl"):
                if len(x[f]) < 25:
                    bad.append(f"{x['id']}: {f} is empty or too short")
            if not re.search(r"clip ?art|pastiche|costume|oriental|folk", x["watch"], re.I):
                bad.append(f"{x['id']}: watch does not say what makes it pastiche")
            if not any(w in (x["what"] + x["subject"]).lower() for w in LOCAL_WORDS):
                bad.append(f"{x['id']}: names no concrete local source")
    ctx.step("every local card has what, subject, layout, watch and an RTL note, and its watch names the pastiche risk",
             not bad, "\n".join(bad))

    # 50 seeds, plain deals and filtered ones
    bad, runs = [], 0
    for kind in ("graphic", "print"):
        for seed in range(50):
            for sector, have, tone in ((None, None, None), ("cafe", set(), "bold"), ("restaurant", {"photos"}, None),
                                       ("events", {"both-languages", "real-data"}, "formal")):
                got, _ = deal.deal(kind, 5, sector, have, tone, seed=seed)
                runs += 1
                fams = [x["family"] for x in got]
                if len(fams) != len(set(fams)):
                    bad.append(f"{kind} seed {seed}: a family twice: {fams}")
                if len(got) >= 3 and not any(x.get("local") for x in got):
                    bad.append(f"{kind} seed {seed} sector={sector}: no local card in {[x['id'] for x in got]}")
                if len(got) != min(5, len({x['family'] for x in deal.D if x['kind'] == kind and
                                           (have is None or deal.satisfied(x['needs'], have))})):
                    bad.append(f"{kind} seed {seed} sector={sector}: {len(got)} dealt")
    ctx.step(f"{runs} graphic and print deals: always a local card, never a family twice, never fewer cards",
             not bad, "\n".join(bad[:8]))

    # a local card the client excluded stays out; with every local card excluded the deal still works
    ex = [x["id"] for x in local["graphic"]]
    got, _ = deal.deal("graphic", 5, exclude=ex, seed=3)
    ctx.step("--exclude of every local card is respected (the deal does not bring one back)",
             len(got) == 5 and not any(x["id"] in ex for x in got))

    # command line: the list shows them, the card shows the source
    r = ctx.py(ctx.sd / "scripts" / "deal.py", "--list", "--kind", "graphic")
    ids = [x["id"] for x in local["graphic"]]
    ctx.step("--list --kind graphic shows the new directions", r.returncode == 0 and bool(ids) and all(i in r.stdout for i in ids),
             r.stdout[-600:])
    r = ctx.py(ctx.sd / "scripts" / "deal.py", "--kind", "print", "--no-history", "--seed", "11")
    ctx.step("the printed card says 'Local source' for a local direction", "Local source:" in r.stdout, r.stdout[-800:])

    # other kinds did not move
    bad = []
    for seed, want in IDENTITY.items():
        got, _ = deal.deal("identity", 5, seed=seed)
        if [x["id"] for x in got] != want:
            bad.append(f"identity seed {seed}: {[x['id'] for x in got]}")
    got, _ = deal.deal("packaging", 5, seed=9)
    if [x["id"] for x in got] != ["character-on-pack", "one-ink-and-finish", "illustrated-wrap", "colour-coded-range", "facts-as-design"]:
        bad.append("packaging seed 9 moved")
    ctx.step("identity and packaging deals for a known seed are unchanged", not bad, "\n".join(bad))
    ctx.step("no local card in identity, packaging or illustration was added by mistake",
             not [x["id"] for x in deal.D if x.get("local") and x["kind"] not in ("graphic", "print")])

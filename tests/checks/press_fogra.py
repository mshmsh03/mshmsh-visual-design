"""press_fogra: how far cmyk.py's press model is from the press it models, measured.
The reference is ECI's PSO Coated v3 (FOGRA51, coated) and PSO Uncoated v3 (FOGRA52, uncoated) ICC profiles. Their
relative-colorimetric table (A2B1) holds the Lab the characterised press prints for any CMYK. This file reads that
table itself (standard library only; the profile's licence forbids redistribution, so the .icc files are not in git:
tests/fixtures/press/fetch.py downloads them) and compares it with cmyk.py's predicted Lab, patch by patch, as CIEDE2000.
Limits: median at most 3, and no primary (C, M, Y, K) or rich black above 5. Without the profiles the check skips."""
import math, random, re, struct, sys

FIXTURES = "press"
PROFILES = {"coated": "PSOcoated_v3.icc", "uncoated": "PSOuncoated_v3_FOGRA52.icc"}
MEDIAN_LIMIT = 3.0
SOLID_LIMIT = 5.0
TVI = {"coated": 16.0, "uncoated": 22.0}      # tone value increase at 50%, ISO 12647-2 printing conditions 1 and 5


# ---- a small ICC reader: the A2B1 table (lut16) of a CMYK -> Lab printer profile -------------------------------
class Profile:
    def __init__(self, path):
        d = open(path, "rb").read()
        if d[12:16] != b"prtr" or d[16:20] != b"CMYK" or d[20:24] != b"Lab ":
            raise ValueError("not a CMYK printer profile with a Lab connection space")
        n = struct.unpack(">I", d[128:132])[0]
        tags = {}
        for i in range(n):
            sig, off, size = struct.unpack(">4sII", d[132 + 12 * i:144 + 12 * i])
            tags[sig] = (off, size)
        off, size = tags[b"A2B1"]                      # relative colorimetric: white is the paper
        t = d[off:off + size]
        if t[:4] != b"mft2":
            raise ValueError("A2B1 is not a lut16 table")
        self.inch, self.outch, self.grid = t[8], t[9], t[10]
        nin, nout = struct.unpack(">HH", t[48:52])
        p = 52
        self.ins = []
        for _ in range(self.inch):
            self.ins.append(struct.unpack(">%dH" % nin, t[p:p + 2 * nin]))
            p += 2 * nin
        cells = self.grid ** self.inch * self.outch
        self.clut = struct.unpack(">%dH" % cells, t[p:p + 2 * cells])
        p += 2 * cells
        self.outs = []
        for _ in range(self.outch):
            self.outs.append(struct.unpack(">%dH" % nout, t[p:p + 2 * nout]))
            p += 2 * nout
        self.name = path

    @staticmethod
    def _curve(table, x):
        pos = x * (len(table) - 1)
        i = min(int(pos), len(table) - 2)
        f = pos - i
        return (table[i] * (1 - f) + table[i + 1] * f) / 65535.0

    def lab(self, cmyk):
        """cmyk 0..1 -> (L, a, b), D50, relative to the paper (the white of the print is L 100)."""
        g = self.grid - 1
        xs = [self._curve(self.ins[i], cmyk[i]) for i in range(4)]
        idx, fr = [], []
        for x in xs:
            pos = x * g
            i = min(int(pos), g - 1)
            idx.append(i)
            fr.append(pos - i)
        out = [0.0, 0.0, 0.0]
        for corner in range(16):
            w, base = 1.0, 0
            for ch in range(4):
                bit = (corner >> ch) & 1
                w *= fr[ch] if bit else 1 - fr[ch]
                base = base * self.grid + idx[ch] + bit
            if w == 0:
                continue
            for o in range(3):
                out[o] += w * self.clut[base * 3 + o]
        v = [self._curve(self.outs[o], out[o] / 65535.0) * 65535.0 for o in range(3)]
        return (v[0] / 65280.0 * 100.0, v[1] / 256.0 - 128.0, v[2] / 256.0 - 128.0)   # legacy 16-bit Lab encoding


# ---- the patches --------------------------------------------------------------------------------------------------
def patches():
    """(name, group, cmyk 0..1). Groups: 'solid' (the limit of 5 applies), 'overprint', 'grey', 'tint', 'mixed'."""
    out = [("paper", "overprint", (0, 0, 0, 0)),
           ("C", "solid", (1, 0, 0, 0)), ("M", "solid", (0, 1, 0, 0)), ("Y", "solid", (0, 0, 1, 0)),
           ("K", "solid", (0, 0, 0, 1)),
           ("M+Y red", "overprint", (0, 1, 1, 0)), ("C+Y green", "overprint", (1, 0, 1, 0)),
           ("C+M blue", "overprint", (1, 1, 0, 0)), ("C+M+Y", "overprint", (1, 1, 1, 0)),
           ("rich black 60/40/40/100", "solid", (0.6, 0.4, 0.4, 1.0))]
    for k in range(10, 100, 10):
        out.append(("K %d%%" % k, "grey", (0, 0, 0, k / 100)))
    for k in (10, 30, 50, 70):                                   # a CMY grey ramp, the way a printer builds a grey
        out.append(("CMY grey %d" % k, "grey", (k / 100, (k * 0.78) / 100, (k * 0.78) / 100, 0)))
    for name, ch in (("C", 0), ("M", 1), ("Y", 2)):
        for t in (10, 25, 50, 75):
            v = [0, 0, 0, 0]
            v[ch] = t / 100
            out.append(("%s %d%%" % (name, t), "tint", tuple(v)))
    rng = random.Random(51)                                      # 50 mixed patches, the same every run, within 300% ink
    while sum(1 for p in out if p[1] == "mixed") < 50:
        v = [round(rng.random(), 2) for _ in range(4)]
        if rng.random() < 0.3:
            v[3] = 0.0
        if sum(v) <= 3.0:
            out.append(("mix %d/%d/%d/%d" % tuple(round(x * 100) for x in v), "mixed", tuple(v)))
    return out


def measure(cm, prof, paper):
    """[(name, group, delta E 2000, model Lab, profile Lab)] for every patch, with the model switched to `paper`."""
    cm.use_paper(paper)
    try:
        rows = []
        for name, group, v in patches():
            m, r = cm.press_lab(v), prof.lab(v)
            rows.append((name, group, cm.de2000(m, r), m, r))
        return rows
    finally:
        cm.use_paper("coated")


def stats(rows):
    de = sorted(r[2] for r in rows)
    return de[len(de) // 2] if len(de) % 2 else (de[len(de) // 2 - 1] + de[len(de) // 2]) / 2, \
        de[min(len(de) - 1, int(math.ceil(0.95 * len(de))) - 1)]


def problems(rows):
    """What is wrong with one paper's rows: the median, a primary or rich black, an overprint."""
    med = stats(rows)[0]
    out = []
    if med > MEDIAN_LIMIT:
        out.append("median %.2f" % med)
    out += ["%s %.1f" % (r[0], r[2]) for r in rows if r[1] in ("solid", "overprint") and r[2] > SOLID_LIMIT]
    return out


# CIEDE2000 test pairs from Sharma, Wu and Dalal (2005), the published reference values: the metric must be right
SHARMA = [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 3.1571, -77.2803), (50, 0, -82.7485), 2.8615),
          ((50, 2.5, 0), (50, 0, -2.5), 4.3065), ((50, 2.5, 0), (73, 25, -18), 27.1492), ((50, -1, 2), (50, 0, 0), 2.3669),
          ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
          ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082), ((50, 2.5, 0), (61, -5, 29), 22.8977),
          ((50, 2.5, 0), (56, -27, -3), 31.9030), ((50, 2.5, 0), (58, 24, 15), 19.4535)]


def report(rows, label):
    med, p95 = stats(rows)
    worst = sorted(rows, key=lambda r: -r[2])[:5]
    return "%s: %d patches, median dE2000 %.2f, 95th percentile %.2f, worst: %s" % (
        label, len(rows), med, p95, "; ".join("%s %.1f" % (r[0], r[2]) for r in worst))


def run(ctx):
    cm = ctx.load("cmyk")
    measured = {}
    off = [(a, b, w, cm.de2000(a, b)) for a, b, w in SHARMA if abs(cm.de2000(a, b) - w) > 0.001]
    ctx.step("cmyk.py's de2000 gives Sharma, Wu and Dalal's published values for %d test pairs" % len(SHARMA), not off, off)
    fake = lambda med, solid: [("x", "mixed", med, 0, 0)] * 5 + [("K", "solid", solid, 0, 0)]
    ctx.step("the limits themselves: median 3.5 fails, a primary or an overprint at 5.5 fails, 2.9 and 4.9 pass",
             problems(fake(3.5, 1)) and problems(fake(1, 5.5)) and problems(fake(1, 1) + [("red", "overprint", 5.5, 0, 0)])
             and not problems(fake(2.9, 4.9)),
             (problems(fake(3.5, 1)), problems(fake(1, 5.5)), problems(fake(2.9, 4.9))))
    folder = ctx.root / "tests" / "fixtures" / FIXTURES
    for paper, fname in PROFILES.items():
        path = folder / fname
        if not path.exists():
            ctx.skip("cmyk.py against the %s press profile" % paper,
                     "%s is missing: run  py tests/fixtures/press/fetch.py  (the profile may not be redistributed)" % fname)
            continue
        prof = Profile(path)
        # the reader itself: a known corner of the table (paper is white, full black is dark)
        w, k = prof.lab((0, 0, 0, 0)), prof.lab((0, 0, 0, 1))
        ctx.step("%s profile read: paper is L 100 and solid black is dark (L %.1f)" % (paper, k[0]),
                 w[0] > 99.5 and abs(w[1]) < 1.5 and abs(w[2]) < 1.5 and k[0] < 40, (w, k))
        rows = measure(cm, prof, paper)
        ctx.step("%s: the %d patches are all there (primaries, overprints, grey ramp, rich black, 50 mixed)" % (paper, len(rows)),
                 len(rows) >= 80 and sum(1 for r in rows if r[1] == "mixed") == 50
                 and sum(1 for r in rows if r[1] == "solid") == 5)
        med, p95 = stats(rows)
        print("     " + report(rows, paper))
        ctx.step("%s: median dE2000 against the profile is %.2f (limit %.1f)" % (paper, med, MEDIAN_LIMIT), med <= MEDIAN_LIMIT, report(rows, paper))
        bad = [(r[0], round(r[2], 1)) for r in rows if r[1] == "solid" and r[2] > SOLID_LIMIT]
        ctx.step("%s: C, M, Y, K and rich black are each within dE2000 %.0f of the profile" % (paper, SOLID_LIMIT), not bad, bad)
        bad = [(r[0], round(r[2], 1)) for r in rows if r[1] == "overprint" and r[2] > SOLID_LIMIT]
        ctx.step("%s: the overprints (red, green, blue, C+M+Y) and the paper are within dE2000 %.0f too" % (paper, SOLID_LIMIT), not bad, bad)
        ctx.step("%s: no problem listed by the limits (%s)" % (paper, "median, primaries, rich black, overprints"), not problems(rows), problems(rows))
        measured[paper] = (med, p95, max(r[2] for r in rows if r[1] == "solid"))
        gain = cm.tone_gain_at_50(paper)
        ctx.step("%s: the model's own 50%% tint gain (%.1f%%) is the press's %s%%" % (paper, gain, TVI[paper]),
                 abs(gain - TVI[paper]) <= 1.5, gain)

    # the plain line in print.md says what was measured: it must stay true to the numbers
    if len(measured) == 2:
        pm = (ctx.sd / "references" / "print.md").read_text(encoding="utf-8")
        said = re.search(r"FOGRA51\) profile on 85 CMYK patches, its printed colours are a median ([\d.]+) \(95th percentile ([\d.]+)\) away"
                         r".*?against PSO Uncoated v3 \(FOGRA52\), a median ([\d.]+) \(95th percentile ([\d.]+)\)", pm, re.S)
        want = ["%.1f" % measured["coated"][0], "%.1f" % measured["coated"][1], "%.1f" % measured["uncoated"][0], "%.1f" % measured["uncoated"][1]]
        ctx.step("print.md says how far cmyk.py is from FOGRA51 and FOGRA52, and the numbers are the measured ones %s" % want,
                 said is not None and list(said.groups()) == want, said.groups() if said else "the line is missing")
        top = open(ctx.sd / "scripts" / "cmyk.py", encoding="utf-8").read().split('"""')[1]
        ctx.step("cmyk.py's own header gives the same measured medians",
                 ("coated median " + want[0]) in top and ("uncoated median " + want[2]) in top, "")

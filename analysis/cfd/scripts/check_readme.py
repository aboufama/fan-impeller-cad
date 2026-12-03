#!/usr/bin/env python3
"""Check of README.md against results.json and the independent review.  Run after readme_fill.py.

  check_readme.py [-v]        -v lists every number with the place it was found in

1. Result table: every row (flow best / low / high in m3/s and CFM, shaft power, rotor thrust) is compared with its own
   entry: best_estimates_per_impeller_free_delivery_1250rpm of results.json, or corrected_results of
   analysis/review_cfd/result.json for the two rows of the review.  The rows of this study must print flow, shaft power
   and thrust exactly as results.json stores them (4 / 2 / 3 decimals): a number printed with fewer decimals would be a
   rounded number rounded again (0.1554 N -> 0.155 -> "0.15").  In the same way: the product-estimate sentence against
   product_estimate_per_impeller_1250rpm, the reviewed values in the headline against the review, and the sentence on the
   longer MRF zone against the summaries of the review's two runs and the percentages of its result.json.
2. Every "<number> m3/s" and "<number> CFM" in the text of the Result block (also the numbers of a list or range that share the
   unit: "0.0830 / 0.0840 m3/s", "148 ... 193 CFM", "174 CFM (157 ... 192)") must be a value of results.json or of
   analysis/review_cfd (result.json, the summaries of its two runs) at the precision at which it is printed; a CFM value may
   be such a flow times 2118.88.  The few numbers that are neither are named below (DERIVED, EXTERNAL).  This finds a number
   typed by hand or left over from an older results.json; it does not prove that a number stands in the right sentence.
3. "X m3/s = Y CFM" must agree with each other, and "2 x N = M" must be right with N a value of the files.
4. No placeholder and no statement of the first version of the file (16 runs, variants not run) is left; the peak velocities
   in the Setup table are those of the review; every run is named; scripts/queue6.sh is named where the queues are listed.
5. Static text that carries numbers or lists of runs: the accuracy of the two cut planes inside the ring (Setup) against
   runs_full of results.json, the runs without a planeX0 file and without sampled fields (Files) against plot_data/, and
   the iterations that run_all.sh asks for against the iterations of results.json.
Exit status 1 if anything fails.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
REVIEW = os.path.abspath(f"{CFD}/../review_cfd")
R = json.load(open(f"{CFD}/results.json"))
RV = json.load(open(f"{REVIEW}/result.json")) if os.path.exists(f"{REVIEW}/result.json") else {}
CFM = R["definitions"]["cfm_per_m3s"]
README = open(f"{CFD}/README.md").read()
VERBOSE = "-v" in sys.argv
NUM = r"(?<![\w.])\d+(?:\.\d+)?(?![\w]|\.\d)"
bad = []
dec = lambda x: len(x.split(".")[1]) if "." in x else 0
same = lambda x, v: abs(float(x) - v) <= 0.5 * 10 ** -dec(x) + 1e-9              # printed number x (string) against the value v


def leaves(o, path="", text=False):
    """(path, number) for every number of a json tree; text=True: for every flow rate written in one of its strings"""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, f"{path}/{k}", text)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, f"{path}[{i}]", text)
    elif text and isinstance(o, str):
        for m in re.finditer(rf"((?:{NUM}\s*(?:/|-|\.\.\.|against|and|to)\s*)*{NUM})\s*m3/s", o):
            for x in re.findall(NUM, m.group(1)):
                yield path + " (text)", float(x)
    elif not text and isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, float(o)


# ---- 1. the Result table and the product estimate, entry by entry ----
block = README.split("<!-- RESULT-BEGIN -->")[1].split("<!-- RESULT-END -->")[0]
BE = {(e["case"], e["direction"]): e for e in R["best_estimates_per_impeller_free_delivery_1250rpm"]}
RC = {e["direction"]: e for e in RV.get("corrected_results", []) if e["case"] == "ring"}
ROW = re.compile(rf"\*{{0,2}}({NUM}) m3/s = ({NUM}) CFM\*{{0,2}} \(low ({NUM}) / high ({NUM}) m3/s, ({NUM}) \.\.\. ({NUM}) CFM\), air toward (.Z), "
                 rf"shaft power ({NUM}) W, axial thrust on the rotor ({NUM}) N")
rows = 0
for line in block.splitlines():
    c = [x.strip() for x in line.split("|")]
    if len(c) < 5 or c[2] not in ("CCW", "CW"):
        continue
    m, case, rows = ROW.search(c[3]), c[1].split()[0], rows + 1
    e = RC.get(c[2]) if "independent review" in c[1] else BE.get((case, c[2]))
    if not m or not e:
        bad.append(f"Result table: row '{c[1]} | {c[2]}' not understood or without an entry")
        continue
    q, cf, ql, qh, cl, ch, to, pw, th = m.groups()
    want = [(q, e["Q_m3s_best"]), (ql, e["Q_m3s_low"]), (qh, e["Q_m3s_high"]), (pw, e["shaft_power_W"]), (th, e["thrust_N"]),
            (cf, e.get("cfm_best", e["Q_m3s_best"] * CFM)), (cl, e.get("cfm_low", e["Q_m3s_low"] * CFM)), (ch, e.get("cfm_high", e["Q_m3s_high"] * CFM))]
    wrong = [f"{x} against {v:.5g}" for x, v in want if not same(x, v)] + ([f"air toward {to}"] if to != e["air_moves_toward"] else [])
    if "independent review" not in c[1]:       # this study: printed as stored, not rounded a second time
        wrong += [f"{x} is not {v} as stored in results.json" for x, v in want[:5] if abs(float(x) - v) > 1e-9]
    if wrong:
        bad.append(f"Result table, row '{c[1]} | {c[2]}': " + ", ".join(wrong))
for e in R["product_estimate_per_impeller_1250rpm"]:
    t = e["twin_unit_cfm_low_best_high"]
    m = re.search(rf"(?<!C){e['direction']}: ({NUM}) m3/s = ({NUM}) CFM \(({NUM}) \.\.\. ({NUM})\), twin unit ({NUM}) CFM \(({NUM}) \.\.\. ({NUM})\)", block)
    want = [e["Q_m3s_best"], e["cfm_best"], e["cfm_low"], e["cfm_high"], t[1], t[0], t[2]]
    if not m or not all(same(x, v) for x, v in zip(m.groups(), want)):
        bad.append(f"product estimate {e['direction']}: the sentence does not give {want}")
# the two sentences that quote the review: its values of the sharp ring, and its run with a longer MRF zone
m = re.search(r"Independent review \([^)]*\): (.*?)\. \*\*The reviewed values", block)
for d, part in zip(("CCW", "CW"), m.group(1).split("; ") if m else []):
    e, g = RC.get(d), re.fullmatch(rf"{d} ({NUM}) m3/s = ({NUM}) CFM \(({NUM}) \.\.\. ({NUM})\), ({NUM}) W, ({NUM}) N", part)
    if not g or not e or not all(same(x, v) for x, v in zip(g.groups(), [e["Q_m3s_best"], e["cfm_best"], e["Q_m3s_low"] * CFM, e["Q_m3s_high"] * CFM,
                                                                           e["shaft_power_W"], e["thrust_N"]])):
        bad.append(f"headline, reviewed values {d}: '{part}' is not the entry of the review")
if RV and not m:
    bad.append("headline: the sentence 'Independent review (...): CCW ...; CW ... **The reviewed values' was not found")
mz = {os.path.basename(os.path.dirname(f)): json.load(open(f)) for f in glob.glob(f"{REVIEW}/runs/mrfz_*/summary.json")}
m = re.search(rf"CCW flow unchanged \(({NUM}) against ({NUM}) m3/s\), shaft power \+({NUM}) %, rotor thrust \+({NUM}) %; CW stays a free jet at ({NUM}) m3/s", block)
if len(mz) == 2:
    t = " ".join(e["effect_on_result"] for e in RV["errors_found"] if "frozen-rotor (MRF) zone" in e["what"])
    pc = re.search(rf"power \+({NUM}) %.*?thrust \+({NUM}) %", t)
    base = [r for r in R["runs"] if r["name"] == "ring_ccw_h077"][0]
    want = [mz["mrfz_ccw_h077"]["Q_m3s"], base["Q_m3s"], float(pc.group(1)), float(pc.group(2)), mz["mrfz_cw_h077"]["Q_m3s"]] if pc else []
    if not m or not pc or not all(same(x, v) for x, v in zip(m.groups(), want)):
        bad.append(f"headline, longer MRF zone: the sentence does not give {want}")

# ---- 2. every flow rate of the Result block: where it may come from, most specific place first ----
flow = lambda p: ("m3s" in p or re.search(r"/Q[^/]*$", p)) and not re.search(r"percent|over|drift|variation", p)
QUOTED = ("best_estimates", "product_estimate", "free_delivery_ring", "mesh_sensitivity", "housing_variants", "closure_sensitivity", "grille_effect",
          "fan_curve", "published", "runs[")
own = list(leaves({k: v for k, v in R.items() if k != "independent_review"}))
first = lambda p: p.startswith(tuple("/" + k for k in QUOTED))
POOL = {"m3/s": [("results.json" + p, v) for p, v in own if flow(p) and first(p)],
        "CFM": [("results.json" + p, v) for p, v in own if "cfm" in p.lower() and "per_m3s" not in p and first(p)]}
POOL["m3/s"] += [("review result.json" + p, v) for p, v in leaves(RV) if flow(p)] + [("review result.json" + p, v) for p, v in leaves(RV, text=True)]
POOL["CFM"] += [("review result.json" + p, v) for p, v in leaves(RV) if "cfm" in p.lower()]
for f in sorted(glob.glob(f"{REVIEW}/runs/*/summary.json")):
    POOL["m3/s"] += [(f"review runs/{os.path.basename(os.path.dirname(f))}/summary.json{p}", v) for p, v in leaves(json.load(open(f))) if p == "/Q_m3s"]
for name, d in R["momentum_diagnosis"].items():           # backflow through the exit plane = forward flow - net flow
    POOL["m3/s"].append((f"results.json/momentum_diagnosis/{name}: Q_forward_m3s of the exit plane - Q_m3s", d["jet_exit_plane"]["Q_forward_m3s"] - d["Q_m3s"]))
POOL["m3/s"] += [("results.json" + p, v) for p, v in own if flow(p) and not first(p)]
POOL["CFM"] += [(p + " x 2118.88", v * CFM) for p, v in POOL["m3/s"]]
K1 = [o for o in R["grille_effect"]["operating_points"]["CCW"] if abs(o["K"] - 1) < 1e-9][0]
ZERO_LIFT = 0.203                                         # m3/s, CCW, analysis/geomcheck (as in readme_judgements.py)
DERIVED = {"m3/s": [], "CFM": [("2 x the sharp ring behind a K = 1 grille (results.json/grille_effect, CCW)", 2 * K1["cfm"])]}
EXTERNAL = {"m3/s": [("zero-lift bound, CCW (analysis/geomcheck)", ZERO_LIFT)],
            "CFM": [("2 x zero-lift bound, CCW", 2 * ZERO_LIFT * CFM), ("box test of a sibling model (research notes)", 754)]}


def source(x, unit):
    for pool in (POOL, DERIVED, EXTERNAL):
        for p, v in pool[unit]:
            if same(x, v):
                return f"{p} = {v:.6g}"
    return None


found = []
block = "\n".join(line for line in block.splitlines() if not line.startswith("|"))            # the table rows are checked in 1.
SEP = r"\s*(?:/|\.\.\.|against|and|,|;)\s*(?:(?:CCW|CW):\s*)?(?:(?:low|high|ring|ringR|ring250|duct)\s+)?"
sums = [(m.group(1), m.group(2), m.end(2)) for m in re.finditer(rf"2 x ({NUM})(?: m3/s)? = ({NUM})", block)]
for m in re.finditer(rf"((?:{NUM}{SEP})*{NUM})\s*(m3/s|CFM)", block):
    found += [(x.group(0), m.group(2), m.start(1) + x.end()) for x in re.finditer(NUM, m.group(1))]
for m in re.finditer(rf"CFM\*{{0,2}} \(({NUM}) \.\.\. ({NUM})\)", block):                # "174 CFM (157 ... 192)"
    found += [(m.group(1), "CFM", m.start()), (m.group(2), "CFM", m.start())]
for m in re.finditer(r"in CFM:([^.]*)\.", block):                                         # "Old / new ends in CFM: CCW low 130 / 123, ..."
    found += [(x, "CFM", m.start()) for x in re.findall(NUM, m.group(1))]
found = [t for t in found if not (t[1] == "CFM" and any(t[2] == e for _, _, e in sums))]  # the M of "2 x N = M CFM": see 3.
seen = {}
for x, unit, pos in sorted(found, key=lambda t: t[2]):
    if (x, unit) in seen:
        continue
    seen[(x, unit)] = source(x, unit)
    if seen[(x, unit)] is None:
        bad.append(f"{x} {unit}: in neither results.json nor the review  [... {block[max(0, pos - 70):pos + 30]!r} ...]")
    elif VERBOSE:
        print(f"  {x:>7s} {unit:4s} <- {seen[(x, unit)]}")

# ---- 3. internal consistency ----
pairs = re.findall(rf"(?<!2 x )({NUM}) m3/s = ({NUM}) CFM", block)
for q, c in pairs:
    if abs(float(q) * CFM - float(c)) > 0.5 * 10 ** -dec(q) * CFM + 0.5:
        bad.append(f"{q} m3/s = {c} CFM: does not agree ({float(q) * CFM:.1f})")
for n, mm, _ in sums:
    ok = (same(mm, 2 * float(n) * CFM) and source(n, "m3/s")) if "." in n else (2 * int(n) == int(mm) and source(n, "CFM"))
    if not ok:
        bad.append(f"2 x {n} = {mm}: wrong, or {n} is not a value of the files")

# ---- 4. placeholders, statements of the first version, static text ----
if "@@" in README:
    bad.append("placeholder '@@' left in README.md")
for marker in ("RESULT", "TABLES", "DETAILS", "CAVEATS"):
    if README.count(f"<!-- {marker}-BEGIN -->") != 1 or README.count(f"<!-- {marker}-END -->") != 1:
        bad.append(f"marker block {marker} missing or doubled")
STALE = ["NOT run", "NOT meshed", "NOT tested", "was not run", "were not run", "prepared but", "are prepared", "11 of 16", "16 finished runs",
         "readme_hand", "Not done (CPU time)"]
bad += [f"statement of the first version left in README.md: '{w}'" for w in STALE if w in README]
if any("below 15 m/s" in line and "earlier version" not in line for line in README.splitlines()):
    bad.append("'below 15 m/s' is stated outside the sentence that corrects it")
if f"of {len(R['runs'])} runs" not in README:
    bad.append(f"README.md does not give the number of runs of results.json ({len(R['runs'])})")
missing = [r["name"] for r in R["runs"] if f"`{r['name']}`" not in README]
if missing:
    bad.append(f"runs of results.json that README.md never names: {missing}")
setup = README.split("## Setup")[1].split("## Meshes")[0]
for v in ((R.get("independent_review") or {}).get("max_velocity_in_saved_fields_ms") or {}).values():
    if f"{v:.1f} m/s" not in setup:
        bad.append(f"Setup table: the peak velocity {v:.1f} m/s of the review is not given")
if "queue6.sh" not in README.split("## Files")[1].split("## How to rerun")[0] or "queue6.sh" not in README.split("## How to rerun")[1]:
    bad.append("scripts/queue6.sh is not named in the Files table and under 'How to rerun'")

# ---- 5. static text with numbers or lists of runs ----
RF = R["runs_full"]
dev = {"fine": 0.0, "medium": 0.0, "bp10": 0.0, "coarse": 0.0}        # largest |plane flux / exact flux - 1| in percent
for r in R["runs"]:
    f = RF[r["name"]]
    if "Q_ringTop_plane_m3s" not in f:
        continue                                                         # bare rotor: no ring planes
    d = max(abs(f[k] / r["Q_m3s"] - 1) for k in ("Q_ringTop_plane_m3s", "Q_ringBottom_plane_m3s")) * 100
    k = "bp10" if r["name"].endswith("_bp10") else "fine" if r["mesh"] == "mesh_h060" else "medium" if r["mesh"] == "mesh_h077" else "coarse"
    dev[k] = max(dev[k], d)
m = re.search(rf"differ from the exact flux by up to ({NUM}) % on the fine mesh,\s+({NUM}) % on the medium mesh \(({NUM}) % at the unsettled 10 Pa point\) "
              rf"and ({NUM}) % on the coarse meshes", README)
if not m or not all(same(x, dev[k]) for x, k in zip(m.groups(), ("fine", "medium", "bp10", "coarse"))):
    bad.append("Setup, cut planes inside the ring: the sentence does not give " + ", ".join(f"{k} {v:.1f} %" for k, v in dev.items()))
have = lambda n, w: os.path.exists(f"{CFD}/plot_data/{n}_{w}.csv")
no_x0 = sorted(r["name"] for r in R["runs"] if have(r["name"], "planeY0") and not have(r["name"], "planeX0"))
no_fields = [r["name"] for r in R["runs"] if not have(r["name"], "planeY0")]
m = re.search(r"No x0 file for ([^;|]*); no sampled fields at all for the (\w+) back-pressure runs", README)
words = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
if not m or sorted(re.findall(r"`([^`]+)`", m.group(1))) != no_x0 or words.get(m.group(2)) != len(no_fields) \
        or not all(abs(r["back_pressure_Pa"]) > 1e-6 for r in R["runs"] if r["name"] in no_fields):
    bad.append(f"Files table: runs without planeX0 are {no_x0}, runs without sampled fields {no_fields}")
sh = open(f"{CFD}/run_all.sh").read()
sh = re.sub(r"\$\{?(\w+)\}?", lambda v: "$" + v.group(1), sh)             # ${v} -> $v
asked = {}                                                               # run -> last end time asked for in run_all.sh
loops = {"$m": ("h102", "h077", "h060"), "$v": ("ringR", "duct", "ring250")}
for line in sh.splitlines():
    line = line.split("#")[0]
    for var, vals in loops.items():
        if var in line:
            break
    else:
        var, vals = None, (None,)
    for val in vals:
        ln = line.replace(var, val) if var else line
        for g in re.finditer(r"--out runs/(\S+).*?--end (\$cw|\d+)", ln):
            e = g.group(2)
            if e == "$cw":                                               # case $v in ringR) cw=350;; *) cw=400;; esac
                e = re.search(rf"{val}\) cw=(\d+)", sh).group(1) if re.search(rf"{val}\) cw=(\d+)", sh) else re.search(r"\*\) cw=(\d+)", sh).group(1)
            asked[g.group(1)] = int(e)
        for g in re.finditer(r"(?:^|\s)runs/(\S+)/Allrun (\d+)", ln):
            asked[g.group(1)] = int(g.group(2))
wrong = {r["name"]: (asked.get(r["name"]), r["iterations"]) for r in R["runs"] if asked.get(r["name"]) != r["iterations"]}
if wrong:
    bad.append(f"run_all.sh does not ask for the iterations of results.json (run: asked, tabulated): {wrong}")

print(f"check_readme.py: Result table {rows} rows, product estimate, reviewed values and longer-MRF-zone sentence against their entries; {len(seen)} different flow rates in the text of the Result block "
      f"({sum(1 for s in seen.values() if s and s.startswith('review'))} found in the review only), {len(pairs)} pairs 'm3/s = CFM', "
      f"{len(sums)} sums '2 x N = M'; {len(STALE)} old statements searched; cut planes, plot_data lists and run_all.sh iterations checked: {len(bad)} failed")
for b in bad:
    print("  FAILED: " + b)
sys.exit(1 if bad else 0)

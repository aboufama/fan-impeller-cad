import json, os, sys, glob
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v5_xfoil import run
ROOT = "/home/user/fan-impeller-cad"
CC = json.load(open(ROOT + "/analysis/xfoil_dat/cad_cuts.json"))["cuts"]
d = sys.argv[1]
jobs = []
for r in CC:
    f = os.path.join(ROOT, d, os.path.basename(r["file"]))
    for pan in ["pane", "ppar140", "ppar180", "ppar200", "ppar220", "ppar240"]:
        jobs.append((f, r["reynolds"], pan))
with ThreadPoolExecutor(max_workers=4) as ex:
    res = list(ex.map(lambda j: run(j[0], j[1], j[2], timeout=150), jobs))
json.dump(res, open(sys.argv[2], "w"), indent=1)
for r in res:
    print("%-16s %-8s loads=%s conv %.2f halted=%s killed=%s CL4=%s CLmax=%s@%s CDmin=%s invL0=%.2f" % (
        os.path.basename(r["file"]), r["paneling"], r["loads"], r["frac"], r["halted"], r["killed"], r["cl4"], r["clmax"],
        r["a_clmax"], r["cdmin"], r.get("inv_alpha_L0", float("nan"))), flush=True)

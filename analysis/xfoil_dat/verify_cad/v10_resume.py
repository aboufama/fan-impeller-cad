import json, os, re, sys, shutil, subprocess, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v5_xfoil import polar, XFOIL, NOFPE, ALPHAS
def one(dat, re_, pan, a0, timeout=120):
    wd = tempfile.mkdtemp(prefix="vxr_")
    try:
        shutil.copy(dat, wd + "/a.dat")
        c = ["PLOP", "G F", "", "LOAD a.dat"] + (["PANE"] if pan == "pane" else ["PPAR", "N %d" % int(pan[4:]), "", ""])
        c += ["OPER", "VPAR", "N 5", "", "VISC %.0f" % re_, "ITER 200", "PACC", "v.pol", "", "ASEQ %g 12 0.5" % a0, "PACC", "", "QUIT"]
        env = dict(os.environ, LD_PRELOAD=NOFPE); env.pop("DISPLAY", None)
        pr = subprocess.run(["timeout", "-s", "KILL", str(timeout), XFOIL], input="\n".join(c) + "\n", cwd=wd, env=env,
                            capture_output=True, text=True, errors="replace")
        vis = polar(wd + "/v.pol"); out = pr.stdout
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    tried = [float(v) for v in re.findall(r"a =\s*([-\d.]+)\s+CL", out.split("v.pol", 1)[-1])]
    return vis, (max(tried) if tried else None), pr.returncode
ROOT = "/home/user/fan-impeller-cad"
for f, re_, pan in [("cad_sharp_te/cut_4-5.dat", 36616, "ppar200"), ("cad_sharp_te/cut_3-4.dat", 43339, "ppar200"),
                    ("cad_sharp_te/cut_2-3.dat", 44825, "pane")]:
    dat = ROOT + "/deliverables/xfoil_dat/" + f
    got = {}; a0 = -4.0; log = []
    for k in range(12):
        vis, last, rc = one(dat, re_, pan, a0)
        for row in vis:
            got.setdefault(round(row[0], 3), row)
        log.append((a0, len(vis), last, rc))
        if last is None or last >= 12 - 1e-9:
            break
        a0 = round(last + 0.5, 3)
    conv = [a for a in got if np.any(np.abs(ALPHAS - a) < 1e-6)]
    print(f, pan, "resumed converged %d/33 = %.3f" % (len(conv), len(conv) / 33), "restarts (start, n_conv, last_tried, rc):", log)

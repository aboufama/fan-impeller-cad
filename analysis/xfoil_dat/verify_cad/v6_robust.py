#!/usr/bin/env python3
"""Robustness: strict test over 6 panelings, and a two-sweep recipe (ASEQ 0 12 0.5; INIT; ASEQ -0.5 -4 -0.5)."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v5_xfoil import run, polar, XFOIL, NOFPE, ALPHAS  # noqa

ROOT = "/home/user/fan-impeller-cad"
PANS = ["pane", "ppar140", "ppar180", "ppar200", "ppar220", "ppar240"]


def two_sweep(dat, re_, paneling, ncrit=5.0, timeout=150):
    wd = tempfile.mkdtemp(prefix="vx2_")
    try:
        shutil.copy(dat, os.path.join(wd, "a.dat"))
        c = ["PLOP", "G F", "", "LOAD a.dat"]
        c += (["PANE"] if paneling == "pane" else ["PPAR", "N %d" % int(paneling[4:]), "", ""])
        c += ["OPER", "VPAR", "N %g" % ncrit, "", "VISC %.0f" % re_, "ITER 200",
              "PACC", "vis.pol", "", "ASEQ 0 12 0.5", "INIT", "ASEQ -0.5 -4 -0.5", "PACC", "", "QUIT"]
        env = dict(os.environ, LD_PRELOAD=NOFPE); env.pop("DISPLAY", None)
        t0 = time.time()
        pr = subprocess.run(["timeout", "-s", "KILL", str(timeout), XFOIL], input="\n".join(c) + "\n", cwd=wd, env=env,
                            capture_output=True, text=True, errors="replace")
        vis = polar(os.path.join(wd, "vis.pol"))
        dt = time.time() - t0
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    conv = sorted(set(a for a in np.round(vis[:, 0], 3) if np.any(np.abs(ALPHAS - a) < 1e-6))) if len(vis) else []
    return dict(file=dat, paneling=paneling, mode="two_sweep", frac=round(len(conv) / 33, 3), killed=pr.returncode in (137, -9),
                secs=round(dt, 1))


def main():
    cc = json.load(open(os.path.join(ROOT, "analysis/xfoil_dat/cad_cuts.json")))
    jobs = []
    for r in cc["cuts"]:
        f = os.path.join(ROOT, r["file"]); fs = f.replace("/cad/", "/cad_sharp_te/")
        for pan in PANS:
            if pan not in ("pane", "ppar200"):
                jobs.append(("strict", fs, r["reynolds"], pan))
            jobs.append(("two", fs, r["reynolds"], pan))
            jobs.append(("two", f, r["reynolds"], pan))

    def do(j):
        kind, f, re_, pan = j
        if kind == "strict":
            r = run(f, re_, pan, timeout=150)
            return dict(file=f, paneling=pan, mode="strict", frac=r["frac"], killed=r["killed"], secs=r["secs"])
        return two_sweep(f, re_, pan)
    with ThreadPoolExecutor(max_workers=3) as ex:
        res = list(ex.map(do, jobs))
    json.dump(res, open(os.path.join(ROOT, "analysis/xfoil_dat/verify_cad/v6_robust.json"), "w"), indent=1)
    for r in res:
        print("%-45s %-9s %-8s frac %.3f killed=%s %ss" % (os.path.relpath(r["file"], ROOT), r["mode"], r["paneling"], r["frac"],
                                                          r["killed"], r["secs"]), flush=True)


if __name__ == "__main__":
    main()

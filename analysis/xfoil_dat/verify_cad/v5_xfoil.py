#!/usr/bin/env python3
"""Verifier's own XFOIL driver: LOAD; PANE or PPAR N 200; OPER; inviscid ASEQ -4 12 1; VPAR N 5; VISC Re;
ITER 200; PACC; ASEQ -4 12 0.5; PACC.  One process per (file, paneling), killed after a timeout.
usage: v5_xfoil.py out.json file:Re [file:Re ...]  [--panel pane,ppar200]"""
import json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

XFOIL = "/usr/bin/xfoil"
NOFPE = "/home/user/fan-impeller-cad/analysis/xfoil_b/nofpe.so"
ALPHAS = np.round(np.arange(-4.0, 12.0001, 0.5), 3)


def polar(path):
    rows = []
    if not os.path.exists(path):
        return np.zeros((0, 7))
    go = False
    for ln in open(path, errors="replace"):
        if ln.strip().startswith("-----"):
            go = True; continue
        if go and ln.strip():
            try:
                v = [float(t) for t in ln.split()]
            except ValueError:
                continue
            if len(v) >= 7 and np.all(np.isfinite(v[:7])):
                rows.append(v[:7])
    return np.array(rows).reshape(-1, 7)


def run(dat, re_, paneling, ncrit=5.0, timeout=240, a0=-4.0, extra_oper=None):
    wd = tempfile.mkdtemp(prefix="vxf_")
    try:
        shutil.copy(dat, os.path.join(wd, "a.dat"))
        c = ["PLOP", "G F", "", "LOAD a.dat"]
        c += (["PANE"] if paneling == "pane" else ["PPAR", "N %d" % int(paneling[4:]), "", ""])
        c += ["OPER", "PACC", "inv.pol", "", "ASEQ -4 12 1", "PACC",
              "VPAR", "N %g" % ncrit, "", "VISC %.0f" % re_, "ITER 200"]
        if extra_oper:
            c += extra_oper
        c += ["PACC", "vis.pol", "", "ASEQ %g 12 0.5" % a0, "PACC", "", "QUIT"]
        env = dict(os.environ, LD_PRELOAD=NOFPE)
        env.pop("DISPLAY", None)
        t0 = time.time()
        try:
            pr = subprocess.run(["timeout", "-s", "KILL", str(timeout), XFOIL], input="\n".join(c) + "\n", cwd=wd,
                                env=env, capture_output=True, text=True, errors="replace")
            out, rc = pr.stdout, pr.returncode
        except Exception as e:  # noqa
            out, rc = str(e), -999
        dt = time.time() - t0
        inv = polar(os.path.join(wd, "inv.pol")); vis = polar(os.path.join(wd, "vis.pol"))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    r = dict(file=dat, re=re_, paneling=paneling, rc=rc, killed=(rc in (137, -9, 124)), secs=round(dt, 1))
    m = re.search(r"Number of input coordinate points:\s*(\d+)", out)
    r["loads"] = m is not None
    r["n_input"] = int(m.group(1)) if m else None
    nodes = re.findall(r"Number of panel nodes\s+(\d+)", out)
    r["panel_nodes_printed"] = [int(v) for v in nodes]
    # LOAD/paneling messages
    pre = out[:out.find(".OPERi")] if ".OPERi" in out else out[:4000]
    keep = []
    for ln in pre.splitlines():
        s = ln.strip()
        if re.search(r"(?i)warn|intersect|corner|TE gap|blunt|sharp|thickness|camber|bad|error|not|LE x,y|"
                     r"TE x,y|Chord|ordering|panel", s) and "xfoil.def" not in s:
            keep.append(s)
    r["load_msgs"] = list(dict.fromkeys(keep))[:25]
    r["inv_n"] = int(len(inv))
    if len(inv) > 2:
        k, b = np.polyfit(inv[:, 0], inv[:, 1], 1)
        r["inv_cla_per_deg"] = float(k); r["inv_alpha_L0"] = float(-b / k)
        r["inv_cl4"] = float(np.interp(4.0, inv[:, 0], inv[:, 1]))
    vout = out.split("vis.pol", 1)[-1]
    r["halted"] = bool(re.search(r"Sequence halted", vout))
    r["n_conv_fail_msgs"] = len(re.findall(r"Convergence failed", vout))
    conv = [a for a in np.round(vis[:, 0], 3) if np.any(np.abs(ALPHAS - a) < 1e-6)] if len(vis) else []
    conv = sorted(set(conv))
    r["n_conv"] = len(conv); r["frac"] = round(len(conv) / len(ALPHAS), 3)
    r["failed"] = [float(a) for a in ALPHAS if a not in conv]
    if len(vis):
        i4 = np.where(np.abs(vis[:, 0] - 4) < 1e-6)[0]
        r["cl4"] = float(vis[i4[0], 1]) if len(i4) else None
        im = int(np.argmax(vis[:, 1])); r["clmax"] = float(vis[im, 1]); r["a_clmax"] = float(vis[im, 0])
        ic = int(np.argmin(vis[:, 2])); r["cdmin"] = float(vis[ic, 2]); r["a_cdmin"] = float(vis[ic, 0])
        r["polar"] = vis[:, :3].tolist()
    else:
        r.update(cl4=None, clmax=None, a_clmax=None, cdmin=None)
    r["tail"] = out[-600:] if not r["loads"] else ""
    return r


def main():
    out_json = sys.argv[1]
    pans = ["pane", "ppar200"]
    jobs = []
    for a in sys.argv[2:]:
        if a.startswith("--panel="):
            pans = a.split("=", 1)[1].split(",")
            continue
    for a in sys.argv[2:]:
        if a.startswith("--"):
            continue
        f, re_ = a.rsplit(":", 1)
        for p in pans:
            jobs.append((f, float(re_), p))
    with ThreadPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(lambda j: run(*j), jobs))
    for r in res:
        print("%-55s Re=%6.0f %-8s loads=%s n=%s nodes=%s inv=%d halted=%s conv=%2d/33 (%.2f) CL4=%s CLmax=%s@%s "
              "CDmin=%s killed=%s %ss" % (
                  os.path.relpath(r["file"], "/home/user/fan-impeller-cad"), r["re"], r["paneling"], r["loads"],
                  r["n_input"], r["panel_nodes_printed"], r["inv_n"], r["halted"], r["n_conv"], r["frac"],
                  r["cl4"], r["clmax"], r["a_clmax"], r["cdmin"], r["killed"], r["secs"]), flush=True)
    json.dump(res, open(out_json, "w"), indent=1)


if __name__ == "__main__":
    main()

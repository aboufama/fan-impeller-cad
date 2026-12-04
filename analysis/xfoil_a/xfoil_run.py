#!/usr/bin/env python3
"""Step 2: XFOIL polars for every section of sections_a.json -> polars/<case>/sec_###.json

    python3 xfoil_run.py                 # all cases, 3 worker processes, skips polars that already exist
    python3 xfoil_run.py base            # only the named case(s)

Cases
    base       all sections, Ncrit 5, free transition
    n9         every tenth section, Ncrit 9
    trip       every tenth section, transition forced at 5 % chord on both sides (XTR 0.05 0.05), Ncrit 5
    re08       every tenth section, Ncrit 5, Reynolds number x 0.8
    lecirc     every tenth section, Ncrit 5, leading edge a semicircle (length 0.5 t) instead of the 2:1 ellipse

Reynolds number of a section: Re = W c / nu with W = sqrt((omega r)^2 + V_REF^2), V_REF = 3.2 m/s
(axial velocity at 203 CFM through the bladed annulus), nu = 1.5e-5 m2/s.

Marches of one polar (angle step 0.5 deg, -12 .. +18 deg)
    start   the first of the small angles START_SMALL that converges from a freshly initialised boundary layer
    up      from the start angle upward
    down    from the start angle downward (boundary layer re-initialised, start angle converged again first)
    top     a second, independent sweep: the highest of 18, 17, ... 12 deg that converges from scratch, then
            DOWNWARD to just above the start angle.  It fills the angles the up-march missed and shows where
            XFOIL has two solutions (stall hysteresis).
    refine  second pass (after all polars exist): every gap of 1.5 deg or more between converged angles is
            entered again from both ends in 0.25-deg steps, by continuation only ("refine-down", "refine-up").
            "python3 xfoil_run.py refine-only" runs just this pass, "no-refine" leaves it out.
Every angle is attempted first as a continuation of the previous point; if that fails the boundary layer is
re-initialised (INIT) and the angle is tried again from scratch.  After 6 failed angles in a row a march goes
on in 2-degree steps until a point converges again.  A point counts as converged only if XFOIL itself reports
rms < 1e-4 within ITER iterations; everything else is recorded as "not converged" and never used as a value.
"""
import json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xf            # noqa: E402

OMEGA = 1250.0 * 2.0 * math.pi / 60.0     # 130.899694 rad/s
NU = 1.5e-5
V_REF = 3.2
NPANEL = 220
ITER = 200
A_LO, A_HI, A_STEP = -12.0, 18.0, 0.5
START_SMALL = (1.0, 0.0, 2.0, -1.0, 3.0, -2.0, 4.0, 5.0, 6.0, 8.0)
START_TOP = (18.0, 17.0, 16.0, 15.0, 14.0, 13.0, 12.0)
N_FAIL_COARSE = 6          # after this many failed angles in a row the march continues in 2-degree steps
WORKERS = 3
TENTH_OFFSET = 5           # every tenth section: indices 5, 15, 25, ...

CASES = {
    "base":   dict(every=1,  ncrit=5.0, xtr=(1.0, 1.0),   re_factor=1.0, le=None),
    "n9":     dict(every=10, ncrit=9.0, xtr=(1.0, 1.0),   re_factor=1.0, le=None),
    "trip":   dict(every=10, ncrit=5.0, xtr=(0.05, 0.05), re_factor=1.0, le=None),
    "re08":   dict(every=10, ncrit=5.0, xtr=(1.0, 1.0),   re_factor=0.8, le=None),
    "lecirc": dict(every=10, ncrit=5.0, xtr=(1.0, 1.0),   re_factor=1.0, le=0.5),
}


def reynolds(sec, factor=1.0):
    u = OMEGA * sec["r"] * 1e-3
    return factor * math.hypot(u, V_REF) * sec["chord"] * 1e-3 / NU


class Runner:
    """One section, one setting: XFOIL sessions (restarted after a crash) and the record of every angle."""

    def __init__(self, sec, ncrit, xtr, re_factor=1.0, npanel=NPANEL, display=None, verbose=False, px=None, py=None):
        self.re = reynolds(sec, re_factor)
        self.px = sec["profile_x"] if px is None else px
        self.py = sec["profile_y"] if py is None else py
        self.ncrit, self.xtr, self.npanel, self.display, self.verbose = ncrit, xtr, npanel, display, verbose
        self.raw, self.restarts, self.recs = [], 0, []
        self.new()

    def new(self):
        self.s = xf.Session(self.px, self.py, self.re, ncrit=self.ncrit, xtr=self.xtr, npanel=self.npanel,
                            itmax=ITER, display=self.display)
        self.is_fresh = True

    def renew(self):
        self.raw += self.s.close()
        self.restarts += 1
        self.new()

    def fresh(self):
        if self.s.alive:
            self.s.init()
            self.is_fresh = True
        else:
            self.renew()

    def attempt(self, a, march, record=True, retry=True):
        """Continuation first; if that fails and retry is on, INIT and once more from scratch."""
        hist = []
        r = None
        for _ in range(2):
            if not self.s.alive:
                self.renew()
            how = "fresh" if self.is_fresh else "cont"
            r = self.s.alfa(a)
            crashed = not self.s.alive
            hist.append({"how": how, "conv": r["conv"], "iters": r["iters"], "rms": r["rms"], "crashed": crashed})
            if r["conv"]:
                self.is_fresh = False
                break
            self.fresh()
            if how == "fresh" or not retry:
                break
        if record:
            self.recs.append({"alpha": a, "march": march, "conv": bool(r["conv"]), "cl_screen": r["cl"],
                              "attempts": hist})
        if self.verbose:
            print("%-11s %6.2f %s %s cl %s cd %s" % (march, a, "ok  " if r["conv"] else "FAIL",
                                                     "/".join(h["how"] for h in hist), r["cl"], r["cd"]))
        return bool(r["conv"])

    def finish(self):
        """Close XFOIL; give every converged record its PACC row (same angle, same CL as on screen)."""
        self.raw += self.s.close()
        for rec in self.recs:
            rec.update(cl=None, cd=None, cdp=None, cm=None, xtr_top=None, xtr_bot=None)
            if rec["conv"]:
                best = None
                for row in self.raw:
                    if abs(row[0] - rec["alpha"]) < 1e-3 and abs(row[1] - rec["cl_screen"]) < 2e-4:
                        best = row
                if best is None:
                    rec["conv"] = False
                    rec["note"] = "converged on screen but no matching PACC row"
                else:
                    rec.update(cl=best[1], cd=best[2], cdp=best[3], cm=best[4], xtr_top=best[5], xtr_bot=best[6])
        return self.recs, self.raw


def run_polar(sec, ncrit, xtr, re_factor=1.0, npanel=NPANEL, a_lo=A_LO, a_hi=A_HI, step=A_STEP,
              display=None, verbose=False, px=None, py=None):
    """One polar.  Returns a dict with one record per (march, angle) and the raw PACC rows."""
    t0 = time.time()
    R = Runner(sec, ncrit, xtr, re_factor, npanel, display, verbose, px, py)

    def march(a_from, a_to, name):
        direction = 1.0 if a_to > a_from else -1.0
        a, nfail = a_from, 0
        while True:
            a = round((a + direction * (step if nfail < N_FAIL_COARSE else 2.0)) / step) * step
            if (direction > 0 and a > a_to + 1e-9) or (direction < 0 and a < a_to - 1e-9):
                break
            nfail = 0 if R.attempt(a, name) else nfail + 1

    a_start = None
    for a0 in START_SMALL:
        if R.attempt(a0, "start"):
            a_start = a0
            break
    if a_start is not None:
        march(a_start, a_hi, "up")
        R.fresh()
        if not R.attempt(a_start, "start", record=False):
            R.fresh()
        march(a_start, a_lo, "down")
    a_top = None
    R.fresh()
    for a0 in START_TOP:
        if R.attempt(a0, "top"):
            a_top = a0
            break
    if a_top is not None:
        march(a_top, (a_start + step) if a_start is not None else a_lo, "top")
    recs, raw = R.finish()
    recs.sort(key=lambda q: (q["alpha"], q["march"]))
    return {"i": sec["i"], "r": sec["r"], "chord": sec["chord"], "pitch_deg": sec["pitch_deg"], "Re": R.re,
            "ncrit": ncrit, "xtr": list(xtr), "npanel": npanel, "iter": ITER, "alpha_start": a_start,
            "alpha_top": a_top, "restarts": R.restarts, "seconds": round(time.time() - t0, 1),
            "n_attempted": len(recs), "n_converged": sum(p["conv"] for p in recs), "points": recs,
            "pacc_rows_raw": raw}


REFINE_MIN_GAP = 1.0       # gaps between converged angles longer than this (1.5 deg and more) are attacked again
REFINE_STEP = 0.25         # ... in quarter-degree steps, by continuation from both ends


def refine_polar(sec, pol, re_factor=1.0, display=None, verbose=False, px=None, py=None):
    """Second pass over the gaps of a finished polar.  Each gap is entered twice, by continuation only and in
    0.25-degree steps: from its upper end downward ("refine-down") and from its lower end upward ("refine-up"),
    each walk going on until a point fails or the other end of the gap is reached.  Where the two walks overlap
    with different values XFOIL has two solutions; both are recorded.  Returns (gaps, records, PACC rows,
    restarts)."""
    conv = sorted(set(round(q["alpha"] * 4) / 4 for q in pol["points"] if q["conv"]))
    gaps = [(lo, hi) for lo, hi in zip(conv[:-1], conv[1:]) if hi - lo > REFINE_MIN_GAP + 1e-9]
    if not gaps:
        return [], [], [], 0
    R = Runner(sec, pol["ncrit"], tuple(pol["xtr"]), re_factor, pol["npanel"], display, verbose, px, py)
    one = lambda a, name="walk", rec=False: R.attempt(a, name, record=rec, retry=False)     # noqa: E731

    def reach(edge, direction):
        """A converged state AT the edge, coming from outside the gap.  direction -1: edge is the upper end."""
        for k in (0, 1, 2):
            c = edge - direction * 0.5 * k
            if c not in conv:
                continue
            R.fresh()
            if one(c):
                a = c
                ok = True
                while ok and abs(a - edge) > 1e-9:
                    a += direction * 0.5
                    ok = one(a)
                if ok:
                    return True
        return False

    done = []
    for lo, hi in gaps:
        for edge, other, direction, name in ((hi, lo, -1.0, "refine-down"), (lo, hi, +1.0, "refine-up")):
            if not reach(edge, direction):
                continue
            a = edge
            while True:
                a = round((a + direction * REFINE_STEP) * 4) / 4
                if abs(a - other) < 1e-9 or not one(a, name, True):
                    break
        done.append([lo, hi])
    recs, raw = R.finish()
    return done, recs, raw, R.restarts


def _task(args):
    case, i, display = args
    path = os.path.join(HERE, "polars", case, "sec_%03d.json" % i)
    if os.path.exists(path):
        return case, i, None
    sec = _task.sections[i]
    c = CASES[case]
    px = py = None
    if c["le"] is not None:
        import numpy as np
        import sections as sc
        px, py, _, _ = sc.profile(np.array(sec["camber_x"]), np.array(sec["camber_y"]), sec["t_over_c"], le=c["le"])
    try:
        res = run_polar(sec, c["ncrit"], c["xtr"], c["re_factor"], display=display, px=px, py=py)
    except Exception as exc:                               # noqa: BLE001  (a dead XFOIL must not stop the campaign)
        return case, i, {"error": repr(exc)}
    res["case"] = case
    tmp = path + ".tmp"
    json.dump(res, open(tmp, "w"))
    os.replace(tmp, path)
    return case, i, {"n_converged": res["n_converged"], "n_attempted": res["n_attempted"],
                     "seconds": res["seconds"], "alpha_start": res["alpha_start"], "alpha_top": res["alpha_top"],
                     "restarts": res["restarts"]}


def _refine_task(args):
    case, i, display = args
    path = os.path.join(HERE, "polars", case, "sec_%03d.json" % i)
    pol = json.load(open(path))
    if "refined" in pol:
        return case, i, None
    sec = _task.sections[i]
    c = CASES[case]
    px = py = None
    if c["le"] is not None:
        import numpy as np
        import sections as sc
        px, py, _, _ = sc.profile(np.array(sec["camber_x"]), np.array(sec["camber_y"]), sec["t_over_c"], le=c["le"])
    t0 = time.time()
    try:
        gaps, recs, raw, restarts = refine_polar(sec, pol, c["re_factor"], display=display, px=px, py=py)
    except Exception as exc:                               # noqa: BLE001
        return case, i, {"error": repr(exc)}
    pol["points"] = sorted(pol["points"] + recs, key=lambda q: (q["alpha"], q["march"]))
    pol["pacc_rows_raw"] += raw
    pol["restarts"] += restarts
    pol["refined"] = {"gaps_attacked": gaps, "points_attempted": len(recs),
                      "points_converged": sum(q["conv"] for q in recs), "seconds": round(time.time() - t0, 1)}
    pol["n_attempted"] = len(pol["points"]); pol["n_converged"] = sum(q["conv"] for q in pol["points"])
    tmp = path + ".tmp"
    json.dump(pol, open(tmp, "w"))
    os.replace(tmp, path)
    return case, i, pol["refined"]


def main():
    import multiprocessing as mp
    secs = json.load(open(os.path.join(HERE, "sections_a.json")))["sections"]
    _task.sections = secs
    cases = [a for a in sys.argv[1:] if a in CASES] or list(CASES)
    display = xf.start_display()
    tasks = []
    for case in cases:
        os.makedirs(os.path.join(HERE, "polars", case), exist_ok=True)
        ev = CASES[case]["every"]
        idx = range(len(secs)) if ev == 1 else range(TENTH_OFFSET, len(secs), ev)
        # the every-tenth sections of the baseline first, so that an interrupted run is still usable
        idx = sorted(idx, key=lambda i: (0 if i % 10 == TENTH_OFFSET else 1, i))
        tasks += [(case, i, display) for i in idx]
    t0 = time.time()
    log = open(os.path.join(HERE, "polars", "run.log"), "a")
    todo = [t for t in tasks if not os.path.exists(os.path.join(HERE, "polars", t[0], "sec_%03d.json" % t[1]))]
    with mp.Pool(WORKERS) as pool:
        if "refine-only" not in sys.argv:
            for n, (case, i, info) in enumerate(pool.imap_unordered(_task, todo, chunksize=1)):
                if info is not None:
                    msg = "%s sec %3d  %s  [%d/%d, %.0f s]" % (case, i, info, n + 1, len(todo), time.time() - t0)
                    print(msg, flush=True)
                    log.write(msg + "\n"); log.flush()
        # second pass: gaps longer than REFINE_MIN_GAP, quarter-degree steps from both ends
        have = [t for t in tasks if os.path.exists(os.path.join(HERE, "polars", t[0], "sec_%03d.json" % t[1]))]
        if "no-refine" in sys.argv:
            have = []
        for n, (case, i, info) in enumerate(pool.imap_unordered(_refine_task, have, chunksize=1)):
            if info is not None and (info.get("gaps_attacked") or info.get("error")):
                msg = "refine %s sec %3d  %s  [%d/%d, %.0f s]" % (case, i, info, n + 1, len(have), time.time() - t0)
                print(msg, flush=True)
                log.write(msg + "\n"); log.flush()
    xf.stop_display()


if __name__ == "__main__":
    main()

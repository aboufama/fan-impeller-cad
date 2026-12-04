#!/usr/bin/env python3
"""Builder B, step 2: XFOIL polars for every blade section.

Every section k gets two fixed-Re polars (XFOIL cannot change Re while a polar is accumulated):
    'lo' : Re = U c / nu                    (U = omega r : relative speed at zero through-flow)
    'hi' : Re = sqrt(U^2 + V_HI^2) c / nu   (V_HI = 7 m/s axial, 443 CFM through the bladed annulus)
The strip solver interpolates between the two in log(Re) at the actual W c / nu, so every section
is evaluated at its own Reynolds number at every flow.

Cases:
    n5   : Ncrit = 5, free transition   -- baseline, all sections
    n9   : Ncrit = 9, free transition   -- every 10th section (k = 5, 15, ...)
    turb : Ncrit = 5, XTR 0.05 0.05     -- every 10th section, forced transition at 5 % chord both sides
    p240, nose2, taper2 : checks on five sections (panel count, nose shape, trailing-edge closing)

Angles -14 .. +20 deg in steps of 0.25 deg, marched up and down from a converged start angle
(see xfoil_driver.run_polar).  Results per polar go to polars/<case>_<k>_<lo|hi>.json (a restart
skips what exists); polars_b.json collects everything.

usage: python3 02_polars.py            (about 45-90 min on 3 cores; restartable)
       python3 02_polars.py --merge-only   (only collect the finished polars into polars_b.json)
"""
import json, os, sys, time
import numpy as np
from multiprocessing import Pool
from common import *
from xfoil_driver import run_polar, ensure_shim

V_HI = 7.0
NPANEL = 160
ITER = 200
A_MIN, A_MAX, DA = -14.0, 20.0, 0.25
SENS = list(range(5, N_SEC, 10))
CHECK = [25, 75, 125, 175, 225]          # sections for the numerical / geometric checks
CASES = dict(n5=dict(ncrit=5.0, xtr=None), n9=dict(ncrit=9.0, xtr=None), turb=dict(ncrit=5.0, xtr=(0.05, 0.05)),
             p240=dict(ncrit=5.0, xtr=None, npanel=240),            # 240 instead of 160 panels
             nose2=dict(ncrit=5.0, xtr=None, nose_aspect=2.0),      # 2:1 semi-ellipse nose instead of the semicircle
             taper2=dict(ncrit=5.0, xtr=None, taper_t=2.0))         # tail taper over 2 instead of 4 thicknesses
PDIR = os.path.join(HERE, 'polars')
NWORK = 3

import importlib.util
_spec = importlib.util.spec_from_file_location('sections_mod', os.path.join(HERE, '01_sections.py'))
SECMOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SECMOD)           # only its profile builder is used here (main() is not run)
S = json.load(open(os.path.join(HERE, 'sections_b.json')))['sections']
_Z = np.load(os.path.join(HERE, 'sections_b.npz'))
PROF = {k: np.array(_Z[f'prof_{k}']) for k in range(N_SEC)}     # in memory before the workers fork
_Z.close()


def reynolds(k, level):
    U = S[k]['U_ms']; c = S[k]['chord_mm'] * 1e-3
    W = U if level == 'lo' else float(np.hypot(U, V_HI))
    return W * c / NU


def fname(case, k, level):
    return os.path.join(PDIR, f'{case}_{k:03d}_{level}.json')


def deficient(d):
    """a polar from the first driver version that stopped early or has a hole longer than 1.5 deg"""
    a = d['alpha']
    if len(a) < 2:
        return True
    return a[0] > A_MIN + 1.5 or a[-1] < A_MAX - 1.5 or max(np.diff(a)) > 1.5 + 1e-9


def job(args):
    case, k, level = args
    fn = fname(case, k, level)
    prev = None
    if os.path.exists(fn):
        prev = json.load(open(fn))
        if prev.get('driver', 1) >= 2 or not deficient(prev):
            return case, k, level, None
    re_ = reynolds(k, level)
    cfg = CASES[case]
    coords = PROF[k]
    if 'nose_aspect' in cfg or 'taper_t' in cfg:
        coords = SECMOD.build_profile(np.array(S[k]['camber_coef']), S[k]['t_over_c'], S[k]['camber_fit_lo'],
                                      nose_aspect=cfg.get('nose_aspect', SECMOD.NOSE_ASPECT),
                                      taper_t=cfg.get('taper_t', SECMOD.TAPER_T))
    npan = cfg.get('npanel', NPANEL)
    p = run_polar(coords, re_, ncrit=cfg['ncrit'], xtr=cfg['xtr'], a_min=A_MIN, a_max=A_MAX, da=DA,
                  iters=ITER, npanel=npan, name=f'sec{k:03d}')
    out = dict(case=case, k=k, level=level, r_mm=S[k]['r_mm'], Re=re_, ncrit=cfg['ncrit'],
               xtr=cfg['xtr'], npanel=npan, iter=ITER,
               alpha=[round(float(v), 3) for v in p['alpha']], cl=[float(v) for v in p['cl']],
               cd=[float(v) for v in p['cd']], cdp=[float(v) for v in p['cdp']], cm=[float(v) for v in p['cm']],
               xtr_top=[float(v) for v in p['xtr_top']], xtr_bot=[float(v) for v in p['xtr_bot']],
               tried=p['tried'], start=p['start'], hangs=p['hangs'], seconds=round(p['seconds'], 1))
    out['driver'] = 2
    if prev is not None:
        out['rerun_of_incomplete_polar'] = dict(n_before=len(prev['alpha']), n_after=len(out['alpha']))
        if len(prev['alpha']) > len(out['alpha']):
            out = dict(prev, driver=2, rerun_of_incomplete_polar=dict(n_before=len(prev['alpha']), n_after=len(p['alpha']), kept='first run'))
    tmp = fn + '.tmp'
    json.dump(out, open(tmp, 'w'))
    os.replace(tmp, fn)
    return case, k, level, (len(p['alpha']), len(p['tried']), p['seconds'], p['hangs'])


def needs_rerun(fn):
    d = json.load(open(fn))
    return d.get('driver', 1) < 2 and deficient(d)


def main():
    os.makedirs(PDIR, exist_ok=True)
    ensure_shim()
    # order: sensitivity sections first at baseline (so that an interrupted run already spans the blade)
    jobs = [('n5', k, lv) for k in SENS for lv in ('lo', 'hi')]
    jobs += [('n5', k, lv) for k in range(N_SEC) if k not in SENS for lv in ('lo', 'hi')]
    jobs += [(c, k, lv) for c in ('n9', 'turb') for k in SENS for lv in ('lo', 'hi')]
    jobs += [(c, k, lv) for c in ('nose2', 'taper2', 'p240') for k in CHECK for lv in ('lo', 'hi')]
    todo = [j for j in jobs if not os.path.exists(fname(*j)) or needs_rerun(fname(*j))]
    if '--merge-only' in sys.argv:          # collect what exists (used when a run was cut short)
        todo = []
    print(f'{len(jobs)} polars, {len(todo)} to run', flush=True)
    t0 = time.time(); n = 0
    if todo:
        with Pool(NWORK) as pool:
            for case, k, level, res in pool.imap_unordered(job, todo):
                n += 1
                if res and (n % 10 == 0 or res[0] < 100):
                    print(f'[{n}/{len(todo)} {time.time() - t0:6.0f}s] {case} k={k:3d} {level}: converged {res[0]} of '
                          f'{res[1]} tried, {res[2]:.0f}s, hangs {res[3]}', flush=True)
    # collect
    allp = {}
    nominal = int(round((A_MAX - A_MIN) / DA)) + 1
    missing = []
    for case, k, level in jobs:
        if not os.path.exists(fname(case, k, level)):
            missing.append(f'{case}_{k:03d}_{level}')
            continue
        allp[f'{case}_{k:03d}_{level}'] = json.load(open(fname(case, k, level)))
    # a section needs both Reynolds levels: drop half pairs
    for key in list(allp):
        if key[:-2] + ('hi' if key.endswith('lo') else 'lo') not in allp:
            missing.append(key + ' (dropped: other Reynolds level missing)'); del allp[key]
    meta = dict(V_HI=V_HI, npanel=NPANEL, iter=ITER, a_min=A_MIN, a_max=A_MAX, da=DA, nominal_points=nominal,
                cases=CASES, sensitivity_sections=SENS, check_sections=CHECK, missing_polars=missing,
                columns='alpha deg, cl, cd, cdp, cm, xtr_top, xtr_bot: converged points only; '
                        'tried = [alpha, converged 0/1, iterations] for every angle that was attempted')
    json.dump(dict(meta=meta, polars=allp), open(os.path.join(HERE, 'polars_b.json'), 'w'))
    print('polars_b.json written:', len(allp), 'polars')


if __name__ == '__main__':
    main()

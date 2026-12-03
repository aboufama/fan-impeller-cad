#!/usr/bin/env python3
"""Running means of a run that is still going (reads postProcessing directly).  hist.py runs/<name> [window]"""
import re, glob, sys
import numpy as np
run = sys.argv[1]; w = int(sys.argv[2]) if len(sys.argv) > 2 else 40
def rd(name, f="surfaceFieldValue"):
    rows = {}
    for fn in sorted(glob.glob(f"{run}/postProcessing/{name}/*/{f}*.dat")):
        for l in open(fn):
            if l.startswith("#") or not l.strip(): continue
            v = re.sub(r"[()]", " ", l).split(); rows[int(float(v[0]))] = [float(x) for x in v[1:]]
    return rows
qp, qm, fo, mo = rd("QplenumPlus"), rd("QplenumMinus"), rd("forcesRotor", "force"), rd("forcesRotor", "moment")
om = float(re.search(r"omega\s+([-0-9.eE+]+)", open(f"{run}/constant/MRFProperties").read()).group(1))
its = sorted(set(qp) & set(fo) & set(mo) & set(qm))
for a in range(60, len(its), w):
    b = its[a:a + w]
    print(f"it {b[0]:4d}-{b[-1]:4d}: Q_plus={np.mean([qp[i][0] for i in b]):+.5f} Q_minus={np.mean([qm[i][0] for i in b]):+.5f} "
          f"Fz={np.mean([fo[i][2] for i in b]):+.4f} P={-np.mean([mo[i][2] for i in b]) * om:.3f}")

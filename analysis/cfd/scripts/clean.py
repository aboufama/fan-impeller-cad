#!/usr/bin/env python3
"""Keep only the last time step of every FINISHED run (processor*/<time>); print what was freed.  clean.py [--dry]"""
import glob, os, shutil, sys

CFD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
dry = "--dry" in sys.argv
freed = 0
for run in sorted(glob.glob(f"{CFD}/runs/*")):
    log = f"{run}/log.simpleFoam"
    if not os.path.exists(log) or "RUN_DONE" not in open(log, errors="replace").read()[-300:]:
        continue                                    # not finished (or running): leave alone
    for pd in glob.glob(f"{run}/processor*"):
        times = sorted((float(t), t) for t in os.listdir(pd) if t.replace(".", "").isdigit())
        for _, t in times[:-1]:
            d = f"{pd}/{t}"
            freed += sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)
            if not dry:
                shutil.rmtree(d)
    for vtk in glob.glob(f"{run}/postProcessing/planesVTK/*"):       # VTK copies of the sampled planes: keep the last
        pass
print(f"{'would free' if dry else 'freed'} {freed / 1e6:.0f} MB")

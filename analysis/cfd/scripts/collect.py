#!/usr/bin/env python3
"""Post-process every run, copy the convergence histories to histories/, gather mesh statistics -> results_raw.json.
(results.json = results_raw.json + the hand-written interpretation, see scripts/finalize.py)"""
import glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFD = os.path.abspath(os.path.join(HERE, ".."))
os.makedirs(f"{CFD}/histories", exist_ok=True)


def mesh_stats(d):
    log = open(f"{d}/log.checkMesh").read()
    g = lambda pat, cast=float: (cast(re.search(pat, log).group(1).rstrip(".")) if re.search(pat, log) else None)
    snappy = open(f"{d}/log.snappyHexMesh").read()
    lv = re.findall(r"Cells per refinement level:\n((?:\s+\d+\s+\d+\n)+)", snappy)
    levels = {int(a): int(b) for a, b in re.findall(r"(\d+)\s+(\d+)", lv[-1])} if lv else {}
    bm = open(f"{d}/system/blockMeshDict").read()
    n = re.search(r"hex \(0 1 2 3 4 5 6 7\) \((\d+) (\d+) (\d+)\)", bm)
    v = re.findall(r"\(([-0-9.e]+) ([-0-9.e]+) ([-0-9.e]+)\)", bm)
    h0 = (float(v[1][0]) - float(v[0][0])) / int(n.group(1))
    patches = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\s+(rotor\w+|baffle\w+|plenum\w+)\s+(\d+)\s+\d+\s*$", log, re.M)}
    return {
        "background_cell_m": round(h0, 6), "cells": g(r"cells:\s+(\d+)", int),
        "cells_per_refinement_level": levels,
        "finest_cell_mm": round(h0 / 2 ** max(levels) * 1e3, 3) if levels else None,
        "blade_surface_cell_mm": round(h0 / 2 ** 7 * 1e3, 3),
        "tip_gap_cell_mm": round(h0 / 2 ** (6 if os.path.basename(d).split("_")[1] == "duct" else 5) * 1e3, 3),   # duct: refGap6
        "hexahedra": g(r"hexahedra:\s+(\d+)", int), "polyhedra": g(r"polyhedra:\s+(\d+)", int),
        "max_non_orthogonality_deg": g(r"non-orthogonality Max: ([0-9.]+)"),
        "avg_non_orthogonality_deg": g(r"non-orthogonality Max: [0-9.]+ average: ([0-9.]+)"),
        "max_skewness": g(r"Max skewness = ([0-9.]+)"), "max_aspect_ratio": g(r"Max aspect ratio = ([0-9.]+)"),
        "min_cell_volume_m3": g(r"Min volume = ([0-9.e+-]+)"),
        "rotorZone_cells": g(r"rotorZone\s+(\d+)", int),
        "boundary_faces": patches,
        "checkMesh_verdict": "Mesh OK" if "Mesh OK." in log else "see log.checkMesh",
        "meshing_time_s": g(r"Finished meshing in = ([0-9.]+) s", float) if False else
                          (float(re.findall(r"Finished meshing in = ([0-9.]+) s", snappy)[-1]) if "Finished meshing in" in snappy else None),
    }


out = {"meshes": {}, "runs": {}, "diagnosis": {}}
for d in sorted(glob.glob(f"{CFD}/mesh_*")):
    if os.path.exists(f"{d}/log.checkMesh") and "MESH_DONE" in open(f"{d}/log.checkMesh").read():
        out["meshes"][os.path.basename(d)] = mesh_stats(d)
for d in sorted(glob.glob(f"{CFD}/runs/*")):
    if not os.path.isdir(f"{d}/postProcessing/forcesRotor") or not glob.glob(f"{d}/postProcessing/QplenumMinus/*/*.dat"):
        continue
    name = os.path.basename(d)
    # averaging window: last 200 iterations; 400 for the run that ends in a limit cycle of ~110 iterations
    # (post.py now finds the cycle itself and averages over whole cycles); 400 for the 5 Pa point that wanders irregularly
    # 50 for the 10 Pa point, whose flow fell from 0.066 to 0.041 m3/s during the run and stayed there for the last 60 iterations
    avg = {"ring_cw_h060": 400, "ring_ccw_h077_bp5": 400, "ring_ccw_h077_bp10": 50}.get(name, 200)
    subprocess.run([sys.executable, f"{HERE}/post.py", d, "--avg", str(avg)], check=True, stdout=subprocess.DEVNULL)
    s = json.load(open(f"{d}/summary.json"))
    link = os.readlink(f"{d}/processor0/constant") if os.path.islink(f"{d}/processor0/constant") else ""
    m = re.search(r"(mesh_\w+)", link)
    s["mesh"] = m.group(1) if m else (json.load(open(f"{d}/mesh.txt")) if os.path.exists(f"{d}/mesh.txt") else None)
    s["case_dir"] = f"analysis/cfd/runs/{name}"
    s["case"] = name.split("_")[0]                 # ring / ringR / ring250 / duct / open (housing variant)
    s["model"] = {"lam": "laminar", "ke": "kEpsilon"}.get(name.split("_")[-1], "kOmegaSST")
    s["finished"] = os.path.exists(f"{d}/log.simpleFoam") and "RUN_DONE" in open(f"{d}/log.simpleFoam").read()[-200:]
    out["runs"][name] = s
    shutil.copy(f"{d}/history.csv", f"{CFD}/histories/{name}_history.csv")
    if os.path.exists(f"{d}/residuals.csv"):
        shutil.copy(f"{d}/residuals.csv", f"{CFD}/histories/{name}_residuals.csv")
    if s.get("back_pressure_Pa") in (0.0, None) and glob.glob(f"{d}/postProcessing/planes/*"):
        subprocess.run([sys.executable, f"{HERE}/sample_post.py", d], check=False)
    # momentum diagnosis (free delivery; needs the forces on ring / wall and the jet planes, see scripts/diag.py)
    if s.get("back_pressure_Pa") in (0.0, None) and glob.glob(f"{d}/postProcessing/jetPlanes/*"):
        subprocess.run([sys.executable, f"{HERE}/diag.py", d], check=False, stdout=subprocess.DEVNULL)
        if os.path.exists(f"{d}/diagnosis.json"):
            out["diagnosis"][name] = json.load(open(f"{d}/diagnosis.json"))
json.dump(out, open(f"{CFD}/results_raw.json", "w"), indent=1)
print(f"{len(out['meshes'])} meshes, {len(out['runs'])} runs -> results_raw.json")
for n, s in out["runs"].items():
    print(f"{n:26s} {s['direction']:3s} bp {s.get('back_pressure_Pa') or 0:5.1f} Pa  Q {s['Q_m3s']:.4f} m3/s {s['cfm']:6.1f} CFM "
          f"-> {s['air_moves_toward']}  P {s['shaft_power_W']:.2f} W  T {s['thrust_Fz_on_rotor_N']:+.3f} N  "
          f"var {s['Q_variation_last_iters_percent']:.2f}%  drift {s['Q_drift_between_halves_percent']:+.2f}%  it {s['iterations']}")

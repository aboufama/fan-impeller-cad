"""Verifier: own XFOIL 6.99 run of every photo .dat.  LOAD, PANE (default 160 nodes) or PPAR N 200 + PANE, OPER inviscid
ASEQ -4 12 1 (PACC to read it), VPAR N 5, VISC Re (from photo_cuts.json, CAD chord + r_mid), ITER 200, PACC polar,
ASEQ -4 12 0.5.  Usage: python3 v7_xfoil.py pane|ppar200 [files...]"""
import json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = '/home/user/fan-impeller-cad'
NOFPE = ROOT + '/analysis/xfoil_b/nofpe.so'
OUT = ROOT + '/analysis/xfoil_dat/verify_photos'
mode = sys.argv[1]
recs = {r['file']: r for r in json.load(open(ROOT + '/analysis/xfoil_dat/photo_cuts.json'))['photos']}
files = sys.argv[2:] or sorted(recs)
def polar(fn):
    rows, go = [], False
    if not os.path.exists(fn): return np.zeros((0, 7))
    for ln in open(fn, errors='replace'):
        if ln.strip().startswith('-----'): go = True; continue
        if go and ln.strip():
            try: rows.append([float(t) for t in ln.split()[:7]])
            except ValueError: pass
    return np.array(rows).reshape(-1, 7)
def run(path, Re, label):
    w = tempfile.mkdtemp(prefix='vph_')
    shutil.copy(path if os.path.isabs(path) else ROOT + '/' + path, w + '/a.dat')
    pan = ['PANE'] if mode == 'pane' else ['PPAR', 'N 200', '', '', 'PANE']
    cmd = ['PLOP', 'G F', '', 'LOAD a.dat'] + pan + ['OPER', 'PACC', 'inv.pol', '', 'ASEQ -4 12 1', 'PACC',
           'VPAR', 'N 5', '', 'VISC %.0f' % Re, 'ITER 200', 'PACC', 'visc.pol', '', 'ASEQ -4 12 0.5', 'PACC', '', 'QUIT']
    env = dict(os.environ, LD_PRELOAD=NOFPE, GFORTRAN_UNBUFFERED_ALL='1'); env.pop('DISPLAY', None)
    try:
        pr = subprocess.run(['timeout', '-s', 'KILL', '700', '/usr/bin/xfoil'], input='\n'.join(cmd + ['']).encode(), cwd=w,
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=760)
        out, rc = pr.stdout.decode('latin1'), pr.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = (e.stdout or b'').decode('latin1'), 'timeout'
    I, V = polar(w + '/inv.pol'), polar(w + '/visc.pol')
    load = out[:out.find('.OPERi')] if '.OPERi' in out else out[:4000]
    res = dict(label=label, rc=rc, Re=Re)
    m = re.search(r'Number of input coordinate points:\s*(\d+)', out); res['n_in'] = int(m.group(1)) if m else None
    m = re.findall(r'Number of panel nodes\s+(\d+)', out); res['panels'] = int(m[-1]) if m else None
    m = re.search(r'(Blunt trailing edge\.\s*Gap =\s*[\d.]+|Sharp trailing edge)', out); res['te'] = m.group(1) if m else None
    res['warn'] = sorted(set(l.strip() for l in load.splitlines() if re.search(r'(?i)warn|error|fail|singular|exceed|too many|cross', l)))
    res['inv_n'] = len(I)
    a = {round(r[0], 2): r[1] for r in I}
    res['inv_CL4'] = a.get(4.0)
    n_req = 33
    res['conv'] = len(V); res['frac'] = len(V) / n_req
    if len(V):
        k4 = [r[1] for r in V if abs(r[0] - 4) < 1e-6]
        res['CL4'] = k4[0] if k4 else None
        k = int(np.argmax(V[:, 1])); res['CLmax'] = V[k, 1]; res['a_CLmax'] = V[k, 0]
        res['CDmin'] = float(V[:, 2].min()); res['a_CDmin'] = float(V[np.argmin(V[:, 2]), 0])
        res['missing'] = [float(x) for x in np.arange(-4, 12.001, 0.5) if not np.any(np.abs(V[:, 0] - x) < 1e-6)]
        res['alpha_CL'] = V[:, :3].tolist()
    res['n_conv_failed_msgs'] = out.count('Convergence failed')
    res['load_text'] = load[-1500:]
    shutil.rmtree(w, ignore_errors=True)
    return res
jobs = [(f, recs[f]['reynolds']['Re'], recs[f]['photo']) for f in files]
with ThreadPoolExecutor(max_workers=10) as ex:
    R = list(ex.map(lambda j: run(*j), jobs))
json.dump(R, open(OUT + '/xfoil_%s.json' % mode, 'w'), indent=1)
for r in R:
    print('p%s %-8s rc %s n_in %s panels %s %s warn %s | inv n %d CL4 %s | Re %.0f conv %d/33 (%.2f) CL4 %s CLmax %s@%s CDmin %s missing %s' % (
        r['label'], mode, r['rc'], r['n_in'], r['panels'], r['te'], r['warn'], r['inv_n'], r['inv_CL4'], r['Re'], r['conv'],
        r['frac'], r.get('CL4'), r.get('CLmax'), r.get('a_CLmax'), r.get('CDmin'), r.get('missing')))

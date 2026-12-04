#!/usr/bin/env python3
"""Reviewer's own XFOIL runner (batch: one command file per run, log split at the OPER prompt).

Independent of both builders' drivers.  Graphics off (PLOP / G F); the Debian binary traps a floating-point
exception in its plot code when graphics are off, so libgfortran's trap switch is made a no-op with a preloaded
shim (rv_nofpe.so, built here from one line of C) -- the same cure builder B found; builder A's cure (plotting on
under Xvfb) is checked separately in r04_xfoil_checks.py.
"""
import os, re, shutil, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = '/usr/bin/xfoil'
SHIM = os.path.join(HERE, 'rv_nofpe.so')


def shim():
    if not os.path.exists(SHIM):
        src = os.path.join(HERE, 'rv_nofpe.c')
        open(src, 'w').write('void _gfortran_set_fpe(int f) { (void)f; }\n')
        subprocess.run(['gcc', '-shared', '-fPIC', '-O2', '-o', SHIM, src], check=True)
    return SHIM


_PROMPT = re.compile(r'\.OPER[vi]a?\s+c>')


def run(coords, alphas, re_=None, ncrit=5.0, xtr=None, npanel=200, iters=200, naca=None, timeout=120,
        init_before_each=False, use_shim=True, plop=True, pane_only=False, keep_log=False):
    """Returns list of dicts (one per alpha, in the order given): alpha, conv, cl, cd, cm, rms, iters, and the log.
    re_=None -> inviscid."""
    d = tempfile.mkdtemp(prefix='rvxf_')
    try:
        cmds = []
        if plop:
            cmds += ['PLOP', 'G F', '']
        if naca:
            cmds += ['NACA %s' % naca]
        else:
            with open(os.path.join(d, 'sec.dat'), 'w') as f:
                f.write('sec\n')
                for x, y in coords:
                    f.write('%.7f %.7f\n' % (x, y))
            cmds += ['LOAD sec.dat']
        if pane_only:
            cmds += ['PANE']
        else:
            cmds += ['PPAR', 'N %d' % npanel, '', '']
        cmds += ['OPER']
        if re_ is not None:
            cmds += ['VISC %.1f' % re_, 'ITER %d' % iters, 'VPAR', 'N %g' % ncrit]
            if xtr is not None:
                cmds += ['XTR', '%g' % xtr[0], '%g' % xtr[1]]
            cmds += ['']
        cmds += ['PACC', 'polar.txt', '']
        n_before = None
        for a in alphas:
            if init_before_each:
                cmds += ['INIT']
            cmds += ['ALFA %.3f' % a]
        cmds += ['PACC', '', 'QUIT']
        env = dict(os.environ)
        env.pop('DISPLAY', None)
        if use_shim:
            env['LD_PRELOAD'] = shim()
        try:
            p = subprocess.run(['timeout', str(timeout), XFOIL], input='\n'.join(cmds) + '\n', cwd=d, env=env,
                               capture_output=True, text=True, errors='replace')
            log = p.stdout; rcode = p.returncode
        except Exception as e:      # noqa: BLE001
            log = ''; rcode = -99
        # split the log at the OPER prompts; the chunk after the prompt that received "ALFA a" starts with the
        # output of that command.  Robust way: find every block that reports an operating point.
        out = []
        chunks = _PROMPT.split(log)
        # chunks that contain a solution report ('a =' line) or a convergence failure, in order
        sol = [c for c in chunks if re.search(r'\ba =\s*[-\d.]+\s+CL =', c) or 'Convergence failed' in c
               or 'Calculating unit vorticity' in c]
        sol = [c for c in chunks if re.search(r'\ba =\s*[-\d.]+\s+CL =', c)]
        k = 0
        for a in alphas:
            rec = dict(alpha=a, conv=False, cl=None, cd=None, cm=None, rms=None, iters=None)
            # find next chunk whose LAST reported alpha matches
            while k < len(sol):
                m = re.findall(r'\ba =\s*([-\d.]+)\s+CL =\s*([-\d.*NaN]+)', sol[k])
                if m and abs(float(m[-1][0]) - a) < 2e-3:
                    c = sol[k]; k += 1
                    try:
                        rec['cl'] = float(m[-1][1])
                    except ValueError:
                        pass
                    mm = re.findall(r'Cm =\s*([-\d.*NaN]+)\s+CD =\s*([-\d.*NaN]+)', c)
                    if mm:
                        try:
                            rec['cm'] = float(mm[-1][0]); rec['cd'] = float(mm[-1][1])
                        except ValueError:
                            pass
                    it = re.findall(r'^\s*(\d+)\s+rms:\s*([-+.\dEe]+|\*+|NaN)', c, re.M)
                    if it:
                        rec['iters'] = int(it[-1][0])
                        try:
                            rec['rms'] = float(it[-1][1])
                        except ValueError:
                            rec['rms'] = float('nan')
                    if re_ is None:
                        rec['conv'] = rec['cl'] is not None
                    else:
                        rec['conv'] = bool('VISCAL:  Convergence failed' not in c and rec['rms'] is not None
                                           and rec['rms'] == rec['rms'] and rec['rms'] < 1e-4
                                           and rec['cl'] is not None and rec['cd'] is not None)
                    break
                k += 1
            out.append(rec)
        # the PACC file (used for the inviscid case, where nothing is printed on screen with graphics off)
        rows = []
        pf = os.path.join(d, 'polar.txt')
        if os.path.exists(pf):
            started = False
            for ln in open(pf, errors='replace'):
                if ln.strip().startswith('-----'):
                    started = True; continue
                if started:
                    try:
                        v = [float(t) for t in ln.split()]
                    except ValueError:
                        continue
                    if len(v) >= 5:
                        rows.append(v)
        if re_ is None:
            for rec in out:
                for v in rows:
                    if abs(v[0] - rec['alpha']) < 2e-3:
                        rec.update(cl=v[1], cd=v[2], cm=v[4], conv=True)
        info = dict(returncode=rcode, n_chunks=len(sol), pacc_rows=rows)
        if keep_log:
            info['log'] = log
        return out, info
    finally:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    import json
    # 1) does the plain recipe (no shim) crash?
    o, i = run(None, [0.0, 4.0], naca='0012', use_shim=False, keep_log=True)
    print('no shim, graphics off, inviscid NACA 0012:', i['returncode'], [(r['alpha'], r['cl']) for r in o])
    print('   log tail:', repr(i['log'][-300:]))
    # 2) with the shim: NACA 0012 inviscid and viscous against known values
    o, i = run(None, [0.0, 4.0, 8.0], naca='0012')
    print('shim, inviscid NACA 0012 (expect CL about 0.483 at 4 deg, 0.966 at 8 deg):', [(r['alpha'], r['cl']) for r in o])
    o, i = run(None, [0.0, 4.0, 8.0], naca='0012', re_=1e6, ncrit=9)
    print('shim, viscous Re 1e6 Ncrit 9 (expect CL about 0.44 at 4 deg, CD about 0.0054 at 0 deg):',
          [(r['alpha'], r['cl'], r['cd'], r['conv']) for r in o])

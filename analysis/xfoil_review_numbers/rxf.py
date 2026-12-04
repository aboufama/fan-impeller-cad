#!/usr/bin/env python3
"""Reviewer's own XFOIL 6.99 driver (written independently of analysis/xfoil_a/xf.py and
analysis/xfoil_b/xfoil_driver.py).

Differences from both builders' drivers
  * BATCH mode: one stdin script per march (a list of ALFA commands), no interactive dialogue.  The
    screen output goes to a file that is watched while XFOIL runs; the process is killed at the first
    "VISCAL:  Convergence failed" (the next batch then starts that angle from a fresh boundary layer in a
    new process) or when the output stops growing (hang).
  * every converged value is read from the screen output (CL 4 decimals, CD 5 decimals) of the point
    itself; the PACC file is only used for the transition locations.
  * headless: plotting off (PLOP / G F) + an own three-line LD_PRELOAD shim (nofpe_rev.c) that makes
    libgfortran's floating-point-trap switch a no-op.  (Without it this Debian build dies with SIGFPE
    at the first operating point; checked with NACA 0012 -- see t1/.)
"""
import os, re, shutil, signal, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = '/usr/bin/xfoil'
SHIM = os.path.join(HERE, 'nofpe_rev.so')
TMPROOT = os.environ.get('RXF_TMP', tempfile.gettempdir())

_SEG = re.compile(r'\.OPERva?\s+c>')
_RMS = re.compile(r'^\s*(\d+)\s+rms:\s*(\S+)\s+max:', re.M)
_ACL = re.compile(r'a =\s*([-\d.]+)\s+CL =\s*(\S+)')
_CD = re.compile(r'Cm =\s*(\S+)\s+CD =\s*(\S+)\s+=>\s+CDf =\s*(\S+)\s+CDp =\s*(\S+)')


def _f(s):
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v == v and abs(v) < 1e30 else None


def parse(text):
    """list of dicts, one per ALFA command that reached the viscous solver, in the order of the output"""
    out = []
    for seg in _SEG.split(text):
        its = _RMS.findall(seg)
        if not its:
            continue
        acl = _ACL.findall(seg)
        cd = _CD.findall(seg)
        complete = bool(acl) and bool(cd)
        rms = _f(its[-1][1])
        failed = 'VISCAL:  Convergence failed' in seg
        d = dict(alpha=_f(acl[-1][0]) if acl else None, cl=_f(acl[-1][1]) if acl else None,
                 cm=_f(cd[-1][0]) if cd else None, cd=_f(cd[-1][1]) if cd else None,
                 cdp=_f(cd[-1][3]) if cd else None,
                 iters=int(its[-1][0]), rms=rms, failed_msg=failed, complete=complete,
                 added='Point added to stored polar' in seg)
        d['conv'] = bool(complete and (not failed) and rms is not None and rms < 1e-4
                         and d['cl'] is not None and d['cd'] is not None)
        out.append(d)
    return out


def run_batch(xy, re_, alphas, ncrit=5.0, xtr=(1.0, 1.0), npanel=160, iters=200, stall_s=25.0,
              wall_s=600.0, kill_on_fail=True, name='sec'):
    """One XFOIL process, fresh boundary layer at alphas[0], then continuation through the list.
    Returns (points, why) where points = parsed points that were finished (the last one may be a
    failure) and why in {'done', 'fail', 'hang', 'died'}."""
    d = tempfile.mkdtemp(prefix='rxf_', dir=TMPROOT)
    try:
        with open(os.path.join(d, 'sec.dat'), 'w') as f:
            f.write(name + '\n')
            for x, y in xy:
                f.write('%.7f %.7f\n' % (x, y))
        L = ['PLOP', 'G F', '', 'LOAD sec.dat', 'PPAR', 'N %d' % npanel, '', '',
             'OPER', 'VISC %.1f' % re_, 'ITER %d' % iters, 'VPAR', 'N %.3f' % ncrit,
             'XTR %.4f %.4f' % (xtr[0], xtr[1]), '', 'PACC', 'polar.txt', '']
        L += ['ALFA %.3f' % a for a in alphas]
        L += ['PACC', '', 'QUIT', '']
        with open(os.path.join(d, 'in.txt'), 'w') as f:
            f.write('\n'.join(L))
        env = dict(os.environ, LD_PRELOAD=SHIM, GFORTRAN_UNBUFFERED_ALL='y')
        env.pop('DISPLAY', None)
        fo = open(os.path.join(d, 'out.txt'), 'wb')
        p = subprocess.Popen(['timeout', '-k', '3', str(int(wall_s)), XFOIL], cwd=d, env=env,
                             stdin=open(os.path.join(d, 'in.txt'), 'rb'), stdout=fo,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        why = 'done'
        last_size, last_change = 0, time.time()
        opath = os.path.join(d, 'out.txt')
        while True:
            rc = p.poll()
            sz = os.path.getsize(opath)
            if sz != last_size:
                if kill_on_fail:
                    with open(opath, 'rb') as g:
                        g.seek(max(0, last_size - 64))
                        if b'VISCAL:  Convergence failed' in g.read():
                            why = 'fail'
                last_size, last_change = sz, time.time()
            if rc is not None:
                if why == 'done' and rc != 0:
                    why = 'died'
                break
            if why == 'fail':
                # let XFOIL finish printing the failed point (a few ms), then stop it
                time.sleep(0.15)
                break
            if time.time() - last_change > stall_s:
                why = 'hang'
                break
            time.sleep(0.05)
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except OSError:
                pass
            p.wait()
        fo.close()
        text = open(opath, 'r', errors='replace').read()
        pts = parse(text)
        # transition locations from the PACC file (converged points only)
        xt = {}
        pf = os.path.join(d, 'polar.txt')
        if os.path.exists(pf):
            started = False
            for ln in open(pf, errors='replace'):
                if ln.strip().startswith('-----'):
                    started = True
                    continue
                if started:
                    v = ln.split()
                    if len(v) >= 7:
                        try:
                            v = [float(t) for t in v[:7]]
                        except ValueError:
                            continue
                        xt[(round(v[0], 3), round(v[1], 4))] = (v[5], v[6], v[2])
        for q in pts:
            if q['conv']:
                k = (round(q['alpha'], 3), round(q['cl'], 4))
                if k in xt:
                    q['xtr_top'], q['xtr_bot'], q['cd_pacc'] = xt[k]
        if why == 'fail':
            # keep everything up to and including the first failed point
            j = next((k for k, q in enumerate(pts) if not q['conv']), None)
            if j is not None:
                pts = pts[:j + 1]
        # drop a trailing incomplete record (process stopped in the middle of a point)
        if pts and not pts[-1]['complete'] and why in ('hang', 'died'):
            pts = pts[:-1]
        return pts, why
    finally:
        shutil.rmtree(d, ignore_errors=True)


def march(xy, re_, alphas, tag, t_end, **kw):
    """Continuation through `alphas` (ordered).  A point that fails by continuation is tried once more
    from a fresh boundary layer (new process); a point that fails from scratch is recorded as not
    converged and the march carries on from scratch at the next angle.
    Returns a list of records {alpha, conv, cl, cd, ..., march, how}."""
    todo = [round(a, 3) for a in alphas]
    recs = []
    nproc = hangs = 0
    while todo and time.time() < t_end:
        pts, why = run_batch(xy, re_, todo, **kw)
        nproc += 1
        n = 0
        for k, q in enumerate(pts):
            # the output must follow the command list
            if q['alpha'] is None or abs(q['alpha'] - todo[k]) > 2e-3:
                break
            n += 1
        pts = pts[:n]
        jf = next((k for k, q in enumerate(pts) if not q['conv']), None)
        if jf is None:
            for k, q in enumerate(pts):
                recs.append(dict(q, march=tag, how='fresh' if k == 0 else 'cont'))
            if n == len(todo) and why == 'done':
                todo = []
            else:
                # hang / death at todo[n]
                if n < len(todo):
                    hangs += 1
                    recs.append(dict(alpha=todo[n], conv=False, cl=None, cd=None, march=tag,
                                     how=('fresh' if n == 0 else 'cont') + ':' + why))
                    todo = todo[n:] if n > 0 else todo[1:]      # after a hang by continuation: retry fresh
                    if n > 0:
                        continue
                else:
                    todo = []
        else:
            for k, q in enumerate(pts[:jf]):
                recs.append(dict(q, march=tag, how='fresh' if k == 0 else 'cont'))
            q = pts[jf]
            recs.append(dict(q, march=tag, how='fresh' if jf == 0 else 'cont'))
            todo = todo[1:] if jf == 0 else todo[jf:]
    for a in todo:           # out of time
        recs.append(dict(alpha=a, conv=False, cl=None, cd=None, march=tag, how='not attempted (time budget)'))
    return recs, nproc, hangs


def polar(xy, re_, a_lo, a_hi, step, ncrit=5.0, xtr=(1.0, 1.0), npanel=160, iters=200,
          starts=(2.0, 1.0, 3.0, 0.0, 4.0, 5.0, -1.0, 6.0), budget_s=420.0, extra_alphas=()):
    """up-march and down-march from a small start angle, then a downward sweep from a_hi ('top') that
    shows the second solution branch and enters gaps from above.  Every attempt is recorded."""
    t0 = time.time()
    t_end = t0 + budget_s
    kw = dict(ncrit=ncrit, xtr=xtr, npanel=npanel, iters=iters)
    recs = []
    nproc = hangs = 0
    a0 = None
    for s in starts:
        pts, why = run_batch(xy, re_, [s], **kw)
        nproc += 1
        if pts and pts[0]['conv']:
            a0 = s
            break
        recs.append(dict(alpha=s, conv=False, cl=None, cd=None, march='start', how='fresh:' + why))
    grid = [round(a_lo + k * step, 3) for k in range(int(round((a_hi - a_lo) / step)) + 1)]
    if a0 is not None:
        up = [a0] + [a for a in grid if a > a0 + 1e-9]
        dn = [a0] + [a for a in reversed(grid) if a < a0 - 1e-9]
        r, n, h = march(xy, re_, up, 'up', t_end, **kw); recs += r; nproc += n; hangs += h
        r, n, h = march(xy, re_, dn, 'down', t_end, **kw); recs += r[1:]; nproc += n; hangs += h
    top = [a for a in reversed(grid) if a0 is None or a > a0 + 1e-9]
    r, n, h = march(xy, re_, top, 'top', t_end, **kw); recs += r; nproc += n; hangs += h
    if extra_alphas:
        # off-grid angles (the builders' quarter-degree points): continuation upward and downward
        ex = sorted(set(round(a, 3) for a in extra_alphas))
        if a0 is not None:
            exu = [a0] + [a for a in ex if a > a0 + 1e-9]
            exd = [a0] + [a for a in reversed(ex) if a < a0 - 1e-9]
            if len(exu) > 1:
                r, n, h = march(xy, re_, exu, 'extra-up', t_end, **kw); recs += r[1:]; nproc += n; hangs += h
            if len(exd) > 1:
                r, n, h = march(xy, re_, exd, 'extra-down', t_end, **kw); recs += r[1:]; nproc += n; hangs += h
    return dict(Re=re_, ncrit=ncrit, xtr=list(xtr), npanel=npanel, iters=iters, a_start=a0,
                points=recs, processes=nproc, hangs=hangs, seconds=round(time.time() - t0, 1))

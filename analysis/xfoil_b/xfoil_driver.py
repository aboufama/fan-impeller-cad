"""Interactive, headless driver for XFOIL 6.99 (one process per polar, own temporary directory).

Notes on the packaged binary (/usr/bin/xfoil, Debian 6.99.dfsg+1-3):
  * it is built with floating-point traps; with graphics switched off (PLOP / G F) its plotting
    code divides by a zero window size after every operating point and the process dies with
    SIGFPE.  nofpe.so (three lines of C, built here on first use, loaded with LD_PRELOAD) makes
    libgfortran's trap switch a no-op, i.e. plain IEEE arithmetic as in an upstream build.
    XFOIL's own numerics are untouched.
  * polars are accumulated with PACC to a file; the Reynolds number cannot be changed while a
    polar is being accumulated, so every polar is a fixed-Re (type 1) polar.
"""
import os, re, shutil, subprocess, tempfile, time, select
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = '/usr/bin/xfoil'
SHIM_C = os.path.join(HERE, 'nofpe.c')
SHIM_SO = os.path.join(HERE, 'nofpe.so')
SHIM_SRC = ('/* XFOIL (Debian build) traps FP exceptions and aborts in its plotting code when graphics\n'
            '   are off; make the trap switch a no-op (plain IEEE arithmetic, as upstream). */\n'
            'void _gfortran_set_fpe(int flags) { (void)flags; }\n')


def ensure_shim():
    if not os.path.exists(SHIM_SO):
        with open(SHIM_C, 'w') as f:
            f.write(SHIM_SRC)
        subprocess.run(['gcc', '-shared', '-fPIC', '-O2', '-o', SHIM_SO + '.tmp%d' % os.getpid(), SHIM_C], check=True)
        os.replace(SHIM_SO + '.tmp%d' % os.getpid(), SHIM_SO)
    return SHIM_SO


class Xfoil:
    def __init__(self, coords, name='sec', npanel=160, timeout_s=600):
        self.dir = tempfile.mkdtemp(prefix='xfb_')
        with open(os.path.join(self.dir, 'sec.dat'), 'w') as f:
            f.write(name + '\n')
            for x, y in coords:
                f.write(f'{x:.7f} {y:.7f}\n')
        env = dict(os.environ)
        env['LD_PRELOAD'] = ensure_shim()
        env['GFORTRAN_UNBUFFERED_ALL'] = '1'
        env.pop('DISPLAY', None)
        self.p = subprocess.Popen(['timeout', str(timeout_s), XFOIL], cwd=self.dir, env=env,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.fd = self.p.stdout.fileno()
        self.alive = True
        self._read(5)
        for c in ('PLOP', 'G F', ''):
            self.cmd(c)
        self.cmd('LOAD sec.dat')
        self.cmd('PPAR'); self.cmd(f'N {npanel}'); self.cmd(''); self.cmd('')

    def _read(self, tmax):
        """read until XFOIL shows a prompt ('c>  ' / 's>  ' / 'r>  ' / 'i>  ') or tmax seconds pass."""
        buf = b''
        t0 = time.time()
        while True:
            left = tmax - (time.time() - t0)
            if left <= 0:
                return buf.decode('latin1'), False
            r, _, _ = select.select([self.fd], [], [], min(left, 1.0))
            if r:
                chunk = os.read(self.fd, 65536)
                if not chunk:
                    self.alive = False
                    return buf.decode('latin1'), False
                buf += chunk
                tail = buf[-12:].rstrip(b' ')
                if tail.endswith((b'c>', b's>', b'r>', b'i>')):
                    # make sure nothing more is coming
                    r2, _, _ = select.select([self.fd], [], [], 0.002)
                    if not r2:
                        return buf.decode('latin1'), True
            elif self.p.poll() is not None:
                self.alive = False
                return buf.decode('latin1'), False

    def cmd(self, c, tmax=30):
        if not self.alive:
            return '', False
        try:
            self.p.stdin.write((c + '\n').encode()); self.p.stdin.flush()
        except (BrokenPipeError, OSError):
            self.alive = False
            return '', False
        return self._read(tmax)

    def setup(self, re_, ncrit, xtr=None, iters=200, polar='polar.txt'):
        self.cmd('OPER')
        self.cmd(f'VISC {re_:.1f}')
        self.cmd('VPAR'); self.cmd(f'N {ncrit:g}')
        if xtr is not None:
            self.cmd('XTR'); self.cmd(f'{xtr[0]:g}'); self.cmd(f'{xtr[1]:g}')
        self.cmd('')
        self.cmd(f'ITER {iters}')
        self.polar = os.path.join(self.dir, polar)
        self.cmd('PACC'); self.cmd(polar); self.cmd('')

    def alfa(self, a, tmax=40):
        """One operating point.  Returns (converged, iterations, cl, cd, rms) parsed from the screen.
        converged = XFOIL's own criterion met (no 'VISCAL:  Convergence failed') AND the point was
        added to the accumulated polar AND the last rms residual printed is below 1e-4."""
        out, ok = self.cmd(f'ALFA {a:.3f}', tmax)
        if not ok:
            self.alive = self.alive and False
            return False, -1, np.nan, np.nan, np.nan
        its = re.findall(r'^\s*(\d+)\s+rms:\s*([-+.\dEe]+|\*+|NaN)', out, re.M)
        cl = re.findall(r'CL =\s*([-\d.Ee+]+)', out)
        cd = re.findall(r'CD =\s*([-\d.Ee+]+)', out)
        def f(v):
            try:
                return float(v)
            except Exception:
                return np.nan
        rms = f(its[-1][1]) if its else np.nan
        conv = (('VISCAL:  Convergence failed' not in out) and ('Point added to stored polar' in out)
                and np.isfinite(rms) and rms < 1.0e-4)
        self.added = 'Point added to stored polar' in out
        return conv, (int(its[-1][0]) if its else 0), (f(cl[-1]) if cl else np.nan), (f(cd[-1]) if cd else np.nan), rms

    def init_bl(self):
        out, _ = self.cmd('INIT')
        if 'will be initialized' not in out:          # INIT is a toggle
            self.cmd('INIT')

    def read_polar(self):
        rows = []
        if os.path.exists(self.polar):
            started = False
            for ln in open(self.polar, errors='replace'):
                if ln.strip().startswith('------'):
                    started = True; continue
                if started and ln.strip():
                    try:
                        v = [float(t) for t in ln.split()]
                    except ValueError:
                        continue
                    if len(v) >= 7 and all(np.isfinite(v)):
                        rows.append(v[:7])
        return np.array(rows).reshape(-1, 7)     # alpha CL CD CDp CM xtr_top xtr_bot

    def close(self):
        try:
            if self.alive:
                self.p.stdin.write(b'\n\nQUIT\n'); self.p.stdin.flush()
                self.p.wait(timeout=3)
        except Exception:
            pass
        try:
            self.p.kill()
        except Exception:
            pass
        try:
            self.p.stdin.close(); self.p.stdout.close()
        except Exception:
            pass
        shutil.rmtree(self.dir, ignore_errors=True)


def run_polar(coords, re_, ncrit=5.0, xtr=None, a_max=20.0, a_min=-14.0, da=0.25,
              starts=(4.0, 2.0, 6.0, 0.0, 8.0, 3.0, 5.0, 1.0, 7.0, -2.0, 10.0, -4.0, 12.0),
              iters=200, npanel=160, max_fail=6, name='sec', tbudget=240.0, t_point=15.0):
    """One fixed-Re (type 1) polar accumulated with PACC.

    1. a start angle is searched in `starts` (fresh boundary layer each time) until one converges;
    2. march UP from it in steps of da to a_max, each point starting from the previous solution;
    3. new XFOIL process: converge the start angle again, march DOWN to a_min.
    After a failed point the boundary layer is re-initialised (INIT) and the same angle is tried
    once more from scratch.  After max_fail consecutive failed angles the march probes ahead in
    1-degree steps for the next angle that converges from scratch, fills the hole from that side
    as far as it converges, and carries on; a direction ends when nothing converges up to the limit.
    XFOIL sometimes never returns from a point (endless loop on NaN): after t_point seconds the
    process is killed, the point counts as failed and a new process carries on.
    Only points that XFOIL itself declared converged are kept (screen status cross-checked against
    the PACC file).  Returns the converged points and the full list of attempts."""
    t0 = time.time()
    tried = {}          # alpha -> [converged, iterations]
    good = {}           # alpha -> (cl, cd) seen on screen for converged points
    rows_all = []
    st = dict(x=None, hangs=0, procs=0)

    def get():
        if st['x'] is None or not st['x'].alive:
            drop()
            st['x'] = Xfoil(coords, name=name, npanel=npanel, timeout_s=int(tbudget) + 120)
            st['x'].setup(re_, ncrit, xtr, iters)
            st['procs'] += 1
        return st['x']

    def drop():
        x = st['x']
        if x is not None:
            try:
                rows_all.append(x.read_polar())
            finally:
                x.close()
        st['x'] = None

    def one(a):
        x = get()
        conv, its, cl, cd, rms = x.alfa(a, t_point)
        if its < 0:                      # no prompt in time, or XFOIL died
            st['hangs'] += 1
            x.alive = False
            drop()
            return False, 0, cl, cd, True
        return conv, its, cl, cd, False

    def attempt(a, allow_retry=True):
        # 'fresh' = this try starts from a newly initialised boundary layer (new process, or INIT after a
        # failure); a from-scratch retry would then only repeat the same computation and is skipped
        fresh = st['x'] is None or not st['x'].alive or st.get('fresh', False)
        conv, its, cl, cd, dead = one(a)
        if not conv and not dead and allow_retry and not fresh:
            st['x'].init_bl()
            conv, its2, cl, cd, dead = one(a)
            its += its2
        key = round(a, 3)
        if conv:
            good[key] = (cl, cd)
        if key not in tried or conv:
            tried[key] = [int(bool(conv)), int(its)]
        if not conv and not dead and st['x'] is not None:
            st['x'].init_bl()
        st['fresh'] = not conv
        return conv

    a0 = None
    try:
        for s in starts:
            if time.time() - t0 > tbudget:
                break
            if attempt(s, allow_retry=False):
                a0 = s
                break
        if a0 is not None:
            for direction in (+1, -1):
                lim = a_max if direction > 0 else a_min
                inside = lambda v: (v - lim) * direction <= 1e-9 and time.time() - t0 < tbudget
                if direction < 0:
                    drop()
                    attempt(a0, allow_retry=False)       # same computation as the first time
                a = a0 + direction * da
                nfail = 0
                while inside(a):
                    if attempt(a):
                        nfail = 0
                        a += direction * da
                        continue
                    nfail += 1
                    if nfail < max_fail:
                        a += direction * da
                        continue
                    # a run of failures: probe ahead in 1-degree steps (fresh boundary layer each time) ...
                    found = None
                    b = a + direction * 1.0
                    while inside(b):
                        if attempt(b, allow_retry=False):
                            found = b
                            break
                        b += direction * 1.0
                    if found is None:
                        break
                    # ... come back toward the hole from its far side ...
                    g = found - direction * da
                    nf2 = 0
                    while (g - a) * direction > 1e-9 and time.time() - t0 < tbudget:
                        if tried.get(round(g, 3), [0])[0]:
                            break
                        if attempt(g, allow_retry=False):
                            nf2 = 0
                        else:
                            nf2 += 1
                            if nf2 >= 3:
                                break
                        g -= direction * da
                    # ... and carry on outward from the far side
                    if st['x'] is not None:
                        st['x'].init_bl()
                        st['fresh'] = True
                    attempt(found, allow_retry=False)
                    a = found + direction * da
                    nfail = 0
    finally:
        drop()
    rows = np.vstack(rows_all) if rows_all else np.zeros((0, 7))
    keep = []
    seen = set()
    for i, r in enumerate(rows):
        key = round(float(r[0]), 3)
        if (key in good and key not in seen and abs(r[1] - good[key][0]) < 2e-3
                and abs(r[2] - good[key][1]) < 2e-4 and r[2] > 0 and abs(r[1]) < 4):
            keep.append(i); seen.add(key)
    rows = rows[keep] if keep else np.zeros((0, 7))
    rows = rows[np.argsort(rows[:, 0])] if len(rows) else rows
    tr = [[a, (v[0] if a in seen else 0), v[1]] for a, v in sorted(tried.items())]
    return dict(alpha=rows[:, 0], cl=rows[:, 1], cd=rows[:, 2], cdp=rows[:, 3], cm=rows[:, 4],
                xtr_top=rows[:, 5], xtr_bot=rows[:, 6], tried=tr, start=a0, hangs=st['hangs'],
                processes=st['procs'], seconds=time.time() - t0)

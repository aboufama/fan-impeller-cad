#!/usr/bin/env python3
"""Thin driver for XFOIL 6.99 (/usr/bin/xfoil): one interactive process per polar, driven through pipes.

Why interactive: the driver has to know after every angle whether the point converged, so that it can
re-initialise the boundary layer (OPER command INIT) and retry before moving on.

Peculiarities of the Debian build that this file works around
  * PPAR crashes with a floating-point trap when plotting is off  -> the panel count is set through an
    xfoil.def settings file in the process's own directory and the top-level command PANE.
  * with plotting switched off ("PLOP / G F") it dies with a floating-point trap (SIGFPE) at the FIRST
    operating point, viscous or not, with or without an X display (checked with NACA 0012); with plotting on
    and no display it stops with "Cannot open display".  -> plotting is left ON and a private Xvfb virtual
    display is started (start_display); the X core font "6x12" the plot library asks for is aliased to the
    built-in font.  Nothing is ever shown or saved from these plots.
  * at start-up it asks "Read settings from file xfoil.def ?" when that file exists -> answered with Y.
  * it writes a boundary-layer dump ":00.bl" into the current directory after every point -> every process
    runs in its own temporary directory, which is deleted afterwards.
"""
import atexit, os, re, select, shutil, signal, subprocess, tempfile, time

XFOIL = "/usr/bin/xfoil"
DEF_TEMPLATE = """   {npan:d}       {ppanel:.4f}   {terat:.4f}   0.2000 | Npan    PPanel  TErat  REFrat
    1.0000   1.0000   1.0000   1.0000 | XrefS1  XrefS2  XrefP1 XrefP2
   10.0000   0.5500   0.0150   0.8000 | Size    plotAR  CHsize ScrnFr
   11.0000   8.5000   0.0000   0.0000 | Xpage   Ypage   Xmargn Ymargn
  T        T                          | Lcolor  Lcursor
    1.0000  -2.0000  -0.5000          | CPmax   CPmin   CPdel
    0.0900   0.7000   0.0200          | XoffAir ScalAir BLUwt
    0.0000   1.5000   0.5000          | CLmin   CLmax   CLdel
    0.0000   0.0400   0.0100          | CDmin   CDmax   CDdel
   -4.0000  10.0000   2.0000          | ALmin   ALmax   ALdel
   -0.2500   0.0000   0.0500          | CMmin   CMmax   CMdel
   1         0.0000   0.0100          | MAtype  Mach    Vaccel
   1         0.0000   9.0000   9.0000 | REtype  Re/10^6 Ncrit1 Ncrit2
    1.0000   1.0000                   | XtripT  XtripB
"""
_PROMPT = re.compile(rb"\s[cisr]>\s*$")
CMD_SECONDS = 60       # no prompt after this long: XFOIL is stuck in a loop (it happens on diverged points) -> kill
_xvfb = None
_LIVE = set()          # process groups of running XFOIL sessions of this Python process


def _kill_all():
    for pid in list(_LIVE):
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass


atexit.register(_kill_all)


def start_display():
    """Start a private Xvfb (once per Python process tree) and return the DISPLAY string."""
    global _xvfb
    if os.environ.get("XFOIL_DISPLAY"):
        return os.environ["XFOIL_DISPLAY"]
    fdir = tempfile.mkdtemp(prefix="xf_fonts_")
    open(os.path.join(fdir, "fonts.dir"), "w").write("0\n")
    open(os.path.join(fdir, "fonts.alias"), "w").write("6x12 fixed\n6x13 fixed\n8x13 fixed\n9x15 fixed\n")
    r, w = os.pipe()
    _xvfb = subprocess.Popen(["Xvfb", "-displayfd", str(w), "-screen", "0", "1280x1024x24", "-nolisten", "tcp",
                              "-fp", fdir + ",built-ins"], pass_fds=(w,), stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    os.close(w)
    num = b""
    t0 = time.time()
    while not num.endswith(b"\n") and time.time() - t0 < 20:
        if select.select([r], [], [], 1.0)[0]:
            c = os.read(r, 16)
            if not c:
                break
            num += c
    os.close(r)
    if not num.strip():
        raise RuntimeError("Xvfb did not start; XFOIL needs an X display on this machine")
    disp = ":" + num.decode().strip()
    os.environ["XFOIL_DISPLAY"] = disp
    return disp


def stop_display():
    global _xvfb
    if _xvfb is not None:
        _xvfb.terminate()
        _xvfb = None


class Session:
    """One XFOIL process with one aerofoil, one Reynolds number and one transition setting, PACC on."""

    def __init__(self, x, y, reynolds, ncrit=5.0, xtr=(1.0, 1.0), npanel=240, itmax=200, display=None,
                 wall_seconds=900, ppanel=1.0, terat=0.15, name="sec"):
        self.dir = tempfile.mkdtemp(prefix="xf_")
        self.polar_file = os.path.join(self.dir, "polar.txt")
        with open(os.path.join(self.dir, "sec.dat"), "w") as f:
            f.write(name + "\n")
            for a, b in zip(x, y):
                f.write("%.6f %.6f\n" % (a, b))
        open(os.path.join(self.dir, "xfoil.def"), "w").write(
            DEF_TEMPLATE.format(npan=npanel, ppanel=ppanel, terat=terat))
        env = dict(os.environ, GFORTRAN_UNBUFFERED_ALL="y", DISPLAY=display or start_display())
        # own process group: XFOIL spins forever on a closed stdin, so a stuck process must be killed together
        # with its "timeout" wrapper (killing the wrapper alone would leave XFOIL running)
        self.p = subprocess.Popen(["timeout", "-k", "5", str(wall_seconds), XFOIL], cwd=self.dir, env=env,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  bufsize=0, start_new_session=True)
        _LIVE.add(self.p.pid)
        self.alive = True
        self.p.stdin.write(b"Y\n")                     # "Read settings from file xfoil.def ?"
        self._wait()
        for c in ("LOAD sec.dat", "PANE", "OPER", "VISC %.1f" % reynolds, "ITER %d" % itmax,
                  "VPAR", "N %.3f" % ncrit, "XTR %.4f %.4f" % tuple(xtr), "", "PACC", "polar.txt", ""):
            out = self.cmd(c)
            if c == "PANE":
                m = re.search(r"Maximum panel corner angle =\s*([\d.]+)", out)
                self.max_corner_angle = float(m.group(1)) if m else None

    def _wait(self, seconds=CMD_SECONDS):
        buf = b""
        t0 = time.time()
        fd = self.p.stdout.fileno()
        while True:
            if time.time() - t0 > seconds:
                self.kill(); break
            if not select.select([fd], [], [], 2.0)[0]:
                if self.p.poll() is not None:
                    self.alive = False; break
                continue
            c = os.read(fd, 65536)
            if not c:
                self.alive = False; break
            buf += c
            if _PROMPT.search(buf[-40:]):
                break
        return buf.decode("latin1", "replace")

    def cmd(self, line, seconds=CMD_SECONDS):
        if not self.alive:
            return ""
        try:
            self.p.stdin.write((line + "\n").encode())
        except (BrokenPipeError, OSError):
            self.alive = False
            return ""
        return self._wait(seconds)

    def alfa(self, a):
        """Returns dict(conv, cl, cd, cm, rms, iters) for one angle (degrees)."""
        out = self.cmd("ALFA %.3f" % a)
        res = {"alpha": a, "conv": False, "cl": None, "cd": None, "cm": None, "rms": None, "iters": None,
               "alive": self.alive}
        m = re.findall(r"^\s*(\d+)\s+rms:\s*([-+.\dEeNna*]+)", out, re.M)
        if m:
            res["iters"] = int(m[-1][0])
            try:
                res["rms"] = float(m[-1][1])
            except ValueError:
                res["rms"] = float("nan")
        m = re.findall(r"a =\s*([-\d.]+)\s+CL =\s*([-\d.*NaN]+)", out)
        if m:
            try:
                res["cl"] = float(m[-1][1])
            except ValueError:
                pass
        m = re.findall(r"Cm =\s*([-\d.*NaN]+)\s+CD =\s*([-\d.*NaN]+)", out)
        if m:
            try:
                res["cm"], res["cd"] = float(m[-1][0]), float(m[-1][1])
            except ValueError:
                pass
        # converged = XFOIL's own criterion (rms < 1e-4, no "VISCAL: Convergence failed").  The messages
        # "MRCHUE/MRCHDU: Convergence failed at ..." belong to the boundary-layer initialisation, not to the point.
        res["conv"] = bool(self.alive and "VISCAL:  Convergence failed" not in out
                           and "Point added to stored polar" in out
                           and res["rms"] is not None and res["rms"] < 1.0e-4)
        m = re.findall(r"Side 1\s+\w+\s+transition at x/c =\s*([\d.]+)", out)
        res["xtr_top"] = float(m[-1]) if m else None
        m = re.findall(r"Side 2\s+\w+\s+transition at x/c =\s*([\d.]+)", out)
        res["xtr_bot"] = float(m[-1]) if m else None
        return res

    def init(self):
        """Make the next point start from a freshly initialised boundary layer (INIT is a toggle)."""
        out = self.cmd("INIT")
        if "assumed to be initialized" in out:
            self.cmd("INIT")

    def kill(self):
        self.alive = False
        try:
            os.killpg(self.p.pid, signal.SIGKILL)
        except OSError:
            pass
        _LIVE.discard(self.p.pid)

    def close(self):
        """Stop the process, return the PACC polar as a list of rows and remove the directory."""
        if self.alive:
            self.cmd("PACC", 20)
            try:
                self.p.stdin.write(b"\nQUIT\n")
                self.p.stdin.close()
            except (BrokenPipeError, OSError):
                pass
            try:
                self.p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self.kill()
        else:
            try:
                self.p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.kill()
        self.kill()                                   # nothing of this process group may survive
        rows = read_polar(self.polar_file)
        shutil.rmtree(self.dir, ignore_errors=True)
        return rows


def read_polar(path):
    """Rows of an XFOIL PACC file: alpha, CL, CD, CDp, CM, Top_Xtr, Bot_Xtr."""
    rows = []
    if not os.path.exists(path):
        return rows
    started = False
    for ln in open(path, errors="replace"):
        if ln.strip().startswith("-----"):
            started = True
            continue
        if started:
            v = ln.split()
            try:
                v = [float(t) for t in v[:7]]
            except ValueError:
                continue
            if len(v) == 7:
                rows.append(v)
    return rows

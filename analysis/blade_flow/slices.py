"""Flow past the blades on cylinders r = const (unrolled flat), as the blade sees it: continuous streamlines, air speed,
pressure and the Bernoulli total p + 1/2 rho W^2, for checking Bernoulli and finding where the air speeds up, slows
down and separates.

  python3 analysis/blade_flow/slices.py          real direction: counter-clockwise seen from the motor side
                                                 (run ring_cw_h077, iteration 800, analysis/blade_flow/work/ring_cw_h077/grid.vtu)
  python3 analysis/blade_flow/slices.py --ccw    the other direction (run ring_ccw_h077, analysis/flowviz/work/grid.vtu)

  -> deliverables/blade_flow/<dir>_r<mm>.png, <dir>_r<mm>_streamlines.csv, <dir>_r<mm>_field.npz

Method
  * The OpenFOAM mesh (cell data turned into point data by the reader, no-slip values on the blades) is cut by the
    cylinder r = const; the cut polygons carry U and p.  Unrolled: s = r * theta (mm), z (mm).
  * W = U - omega x r: the air's velocity relative to the turning blade.  The streamlines are those of (W_theta, W_z) on
    the cylinder; the small radial part W_r is left out of the paths but kept in |W| and in the Bernoulli total.
  * The six blade passages are averaged (each rotated onto the first), so the picture repeats exactly every 60 deg.
  * Drawn so that the air goes down the page and the relative air comes from the left (the blades move to the left):
    real direction x = s, y = -z; other direction x = -s, y = z.  Both are the view from the axis outward.
  * Seeds sit on a line upstream, spaced by equal amounts of air (equal flux of the downward speed), so where the
    lines crowd together the air is faster, where they spread it is slower (exact in 2D; here the flow also moves a
    little in radius).
  * Bernoulli in the turning frame: p/rho + W^2/2 - (omega r)^2/2 is constant along a streamline where there is no
    friction.  On r = const the last term is the same everywhere, so p + 1/2 rho W^2 (the "Bernoulli total") stays
    constant where Bernoulli holds and drops where energy is lost: boundary layers, separation, wakes.
  * Loss = 1/2 rho (omega r)^2 - (p + 1/2 rho W^2): the energy the air has lost compared with still room air (both
    open boundaries of the run are at total pressure 0, so air drawn from the room arrives with loss 0).  It is
    worked out point by point, so it does not depend on the streamlines.
"""
import glob, json, math, os, sys
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy as v2n, numpy_to_vtk as n2v
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from scipy.ndimage import map_coordinates, label

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CCW = "--ccw" in sys.argv
GRID = os.path.join(ROOT, "analysis", "flowviz", "work", "grid.vtu") if CCW else os.path.join(HERE, "work", "ring_cw_h077", "grid.vtu")
OMZ = 130.899694 if CCW else -130.899694            # rad/s about +Z
SIG, TAU = (-1.0, 1.0) if CCW else (1.0, -1.0)       # x = SIG * s, y = TAU * z
TAG = "other_direction" if CCW else "real_direction"
DIRTXT = ("Fan turning the other way (clockwise seen from the motor side)" if CCW else
          "Fan turning the way the real one does (counter-clockwise seen from the motor side)")
OUT = os.path.join(ROOT, "deliverables", "blade_flow"); os.makedirs(OUT, exist_ok=True)
RHO = 1.2
D = 0.15                                              # grid step, mm
RADII = [(50.0, "near the hub, saw cut 6|7"), (72.5, "middle of the blade, saw cut 4|5"), (92.0, "outer blade, saw cut 2|3")]
NSEED = 18                                            # streamlines per blade passage

for f in glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf"):
    font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 11, "axes.edgecolor": "#c9ced8", "axes.labelcolor": "#444",
                     "xtick.color": "#555", "ytick.color": "#555"})
INK, GRIDC, BLADE = "#1d2330", "#e3e6ec", "#c3c9d1"
SPEED = LinearSegmentedColormap.from_list("speed", ["#f4f8fe", "#cce3fd", "#84b9f3", "#257de0", "#1b64be", "#0f4a96", "#0a2f61"])
PRESS = LinearSegmentedColormap.from_list("press", ["#0f4a96", "#519ced", "#cce3fd", "#f2f2f2", "#fbd3bd", "#f08a52", "#b5400d"])
LOSS = LinearSegmentedColormap.from_list("loss", ["#f7f7f7", "#fbd3bd", "#f5a26e", "#e76624", "#b5400d", "#6e2405"])


def read_grid():
    r = vtk.vtkXMLUnstructuredGridReader(); r.SetFileName(GRID); r.Update()
    return r.GetOutput()


def cut(grid, r_mm):
    """triangulated cut of the mesh by the cylinder r = r_mm: points (m) and the point data U, p"""
    q = vtk.vtkQuadric(); r0 = r_mm / 1e3
    q.SetCoefficients(1, 1, 0, 0, 0, 0, 0, 0, 0, -r0 * r0)
    c = vtk.vtkCutter(); c.SetInputData(grid); c.SetCutFunction(q); c.SetValue(0, 0.0); c.Update()
    t = vtk.vtkTriangleFilter(); t.SetInputConnection(c.GetOutputPort()); t.Update()
    o = t.GetOutput()
    P = v2n(o.GetPoints().GetData()).astype(float)
    tri = v2n(o.GetPolys().GetConnectivityArray()).reshape(-1, 3)
    pd = o.GetPointData()
    return P, tri, v2n(pd.GetArray("U")).astype(float), v2n(pd.GetArray("p")).astype(float)


def periodic_field(grid, r_mm):
    """one blade passage on a regular grid (x, y in mm), averaged over the six passages"""
    P, tri, U, p = cut(grid, r_mm)
    r = r_mm / 1e3; per = 2 * np.pi * r_mm / 6
    th = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2] * 1e3
    ur = U[:, 0] * np.cos(th) + U[:, 1] * np.sin(th); ut = -U[:, 0] * np.sin(th) + U[:, 1] * np.cos(th)
    wt = ut - OMZ * r; wz = U[:, 2]; w = np.sqrt(wt ** 2 + wz ** 2 + ur ** 2)
    zlo, zhi = z.min(), z.max()
    # window: x in [x0, x0 + per), y over the whole cut
    xs = np.arange(0, per, D); ys = np.arange(TAU * zhi if TAU < 0 else zlo, (TAU * zlo if TAU < 0 else zhi), D)
    X, Y = np.meshgrid(xs, ys)
    acc = {k: [] for k in ("wx", "wy", "w", "p")}
    img = vtk.vtkImageData(); img.SetDimensions(len(xs), len(ys), 1); img.SetOrigin(xs[0], ys[0], 0); img.SetSpacing(D, D, 1)
    for k in range(6):
        thk = np.angle(np.exp(1j * (th - k * np.pi / 3)))            # this passage onto the first, seam at +-180 deg
        x = SIG * r_mm * thk; y = TAU * z
        bad = np.ptp(thk[tri], axis=1) > np.pi / 2                    # triangles across the seam
        # the window sits at s in [0, per) for SIG = +1 and at s in (-per, 0] for SIG = -1; both away from the seam
        poly = vtk.vtkPolyData(); pts = vtk.vtkPoints(); pts.SetData(n2v(np.column_stack((x, y, 0 * x)), deep=1))
        poly.SetPoints(pts)
        cells = vtk.vtkCellArray(); good = tri[~bad].astype(np.int64)
        cells.SetData(n2v(np.arange(0, 3 * len(good) + 1, 3, dtype=np.int64), deep=1), n2v(good.ravel(), deep=1))
        poly.SetPolys(cells)
        for key, val in (("wx", SIG * wt), ("wy", TAU * wz), ("w", w), ("p", RHO * p)):
            arr = n2v(np.ascontiguousarray(val), deep=1); arr.SetName(key); poly.GetPointData().AddArray(arr)
        pr = vtk.vtkProbeFilter(); pr.SetInputData(img); pr.SetSourceData(poly); pr.Update()
        o = pr.GetOutput(); ok = v2n(o.GetPointData().GetArray("vtkValidPointMask")).astype(bool).reshape(len(ys), len(xs))
        for key in acc:
            A = v2n(o.GetPointData().GetArray(key)).reshape(len(ys), len(xs)).astype(float)
            acc[key].append(np.where(ok, A, np.nan))
    F = {}
    for key, L in acc.items():
        A = np.array(L); n_ok = np.isfinite(A).sum(0)
        F[key] = np.where(n_ok >= 4, np.nanmean(A, axis=0), np.nan)
    F.update(xs=xs, ys=ys, per=per, r=r_mm)
    # keep the rows where the whole width is fluid or blade (drop the far ends of the cut)
    # the blade is the big hole; small holes are cells VTK could not slice (non-manifold polyhedra at the edge of the
    # turning zone): fill those from their neighbours
    hole = ~np.isfinite(F["w"])
    lab, n = label(np.c_[hole, hole])                          # two periods side by side so the blade is one piece
    sizes = np.bincount(lab.ravel())[1:]
    big = 1 + int(np.argmax(sizes))
    blade = (lab == big)
    blade = blade[:, :hole.shape[1]] | blade[:, hole.shape[1]:]
    small = hole & ~blade
    for key in ("wx", "wy", "w", "p"):
        A = F[key].copy()
        for _ in range(400):
            if not np.isnan(A[small]).any():
                break
            P_ = np.pad(A, 1, mode="wrap")
            nb = np.stack([P_[:-2, 1:-1], P_[2:, 1:-1], P_[1:-1, :-2], P_[1:-1, 2:]])
            fill = np.nanmean(nb, axis=0)
            m = small & np.isnan(A) & np.isfinite(fill)
            A[m] = fill[m]
        F[key] = A
    F["solid"] = blade
    return F


def trim(F, up, down):
    """y window: from 'down' mm below the blade to 'up' mm above it"""
    rows = np.where(F["solid"].any(1))[0]
    yb0, yb1 = F["ys"][rows.min()], F["ys"][rows.max()]
    m = (F["ys"] >= yb0 - down) & (F["ys"] <= yb1 + up)
    for k in ("wx", "wy", "w", "p", "solid"):
        F[k] = F[k][m]
    F["ys"] = F["ys"][m]; F["yb"] = (yb0, yb1)
    return F


def sample(F, x, y, key):
    j = np.mod(x - F["xs"][0], F["per"]) / D; i = (y - F["ys"][0]) / D
    return map_coordinates(np.nan_to_num(F[key], nan=0.0), [i, j], order=1, mode="grid-wrap")


def inside(F, x, y):
    j = np.mod(x - F["xs"][0], F["per"]) / D; i = (y - F["ys"][0]) / D
    return map_coordinates(F["solid"].astype(float), [i, j], order=1, mode="grid-wrap") > 0.5


def trace(F, x0, y0, h=0.08, nmax=9000):
    """all seeds at once: RK4 along the unit direction of (wx, wy), step h mm; a line stops at the bottom of the window
    or if it runs into a blade"""
    def v(P):
        a, b = sample(F, P[:, 0], P[:, 1], "wx"), sample(F, P[:, 0], P[:, 1], "wy"); n = np.maximum(np.hypot(a, b), 1e-9)
        return np.column_stack((a / n, b / n))
    P = np.column_stack((x0, np.full(len(x0), y0))).astype(float)
    hist = [P.copy()]; alive = np.ones(len(P), bool); end = np.full(len(P), -1)
    ybot = F["ys"][0] + 0.5
    for it in range(nmax):
        k1 = v(P); k2 = v(P + 0.5 * h * k1); k3 = v(P + 0.5 * h * k2); k4 = v(P + h * k3)
        Pn = P + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        stop = alive & ((Pn[:, 1] < ybot) | inside(F, Pn[:, 0], Pn[:, 1]))
        end[stop] = it + 1; alive &= ~stop
        P = np.where(alive[:, None], Pn, P); hist.append(P.copy())
        if not alive.any():
            break
    H = np.array(hist)
    return [H[:(end[i] if end[i] > 0 else len(H)), i] for i in range(len(P))]


def seeds(F):
    """NSEED points on a line 1 mm below the top of the window, equal downward flux between neighbours"""
    y0 = F["ys"][-1] - 1.0
    xs = F["xs"]; q = np.clip(-sample(F, xs, np.full_like(xs, y0), "wy"), 0, None)
    c = np.concatenate([[0], np.cumsum(0.5 * (q[1:] + q[:-1]) * D)]); c /= c[-1]
    return np.interp((np.arange(NSEED) + 0.5) / NSEED, c, xs), y0


def blade_box(F):
    """x range and y range of the blade in the window, and its pieces (blade may be split across the window edge)"""
    S = F["solid"]
    lab, n = label(np.c_[S, S])                                   # two periods side by side: one whole blade
    best = max(range(1, n + 1), key=lambda k: (lab == k).sum())
    ii, jj = np.where(lab == best)
    xs2 = np.r_[F["xs"], F["xs"] + F["per"]]
    return xs2[jj].min(), xs2[jj].max(), F["ys"][ii].min(), F["ys"][ii].max()


def pick(F, lines, xb0, xb1):
    """three lines past blade 0 at mid-chord: the first one above it (suction side), the first one below it (pressure
    side), and the one half a passage of air above the first (mid passage)"""
    xm = 0.5 * (xb0 + xb1)
    col = F["solid"][:, int(round((np.mod(xm - F["xs"][0], F["per"])) / D)) % len(F["xs"])]
    idx = np.where(col)[0]; runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
    run = max(runs, key=len); b_lo, b_hi = F["ys"][run.min()], F["ys"][run.max()]
    def y_at(n, k):
        L = lines[n]; x = L[:, 0] + k * F["per"]
        if x.min() > xm or x.max() < xm or L[-1, 1] > F["ys"][0] + 1.0:   # must pass xm and run all the way through
            return None
        return L[np.argmin(np.abs(x - xm)), 1]
    cand = [(n, k, y_at(n, k)) for n in range(len(lines)) for k in range(-3, 4)]
    cand = [c for c in cand if c[2] is not None]
    nA, kA, _ = min([c for c in cand if c[2] > b_hi], key=lambda c: c[2])
    nC, kC, _ = max([c for c in cand if c[2] < b_lo], key=lambda c: c[2])
    nB = nA + len(lines) // 2; kB = kA + nB // len(lines); nB %= len(lines)    # equal air between seeds: half a passage
    if y_at(nB, kB) is None:
        nB, kB, _ = min(cand, key=lambda c: abs(c[2] - (b_hi + 0.3 * F["per"])))
    return [("A", "suction side", (kA, lines[nA], 0)), ("B", "mid passage", (kB, lines[nB], 0)),
            ("C", "pressure side", (kC, lines[nC], 0))]


def draw_map(ax, F, Z, cmap, norm, lines, picks, x0, ncopy, label_txt):
    per = F["per"]
    k0 = int(np.floor((x0 - F["xs"][0]) / per)); ks = range(k0, k0 + ncopy + 2)     # copies covering the view
    Zt = np.tile(Z, (1, len(ks))); xt = np.concatenate([F["xs"] + k * per for k in ks])
    im = ax.pcolormesh(xt, F["ys"], np.ma.masked_invalid(Zt), cmap=cmap, norm=norm, shading="auto", rasterized=True)
    S = np.tile(F["solid"], (1, len(ks))).astype(float)
    ax.contourf(xt, F["ys"], S, levels=[0.5, 1.5], colors=[BLADE]); ax.contour(xt, F["ys"], S, levels=[0.5], colors=[INK], linewidths=0.9)
    for L in lines:
        for k in range(-4, ncopy + 5):
            ax.plot(L[:, 0] + k * per, L[:, 1], color=INK, lw=0.5, alpha=0.8, solid_capstyle="round")
    W = ncopy * per; labs = []
    for name, _, (k, L, y) in picks:
        ax.plot(L[:, 0] + k * per, L[:, 1], color="white", lw=3.2, solid_capstyle="round")
        ax.plot(L[:, 0] + k * per, L[:, 1], color=INK, lw=1.6, solid_capstyle="round")
        xv = L[:, 0] + k * per; ok = np.where((xv > x0 + 0.035 * W) & (L[:, 1] < F["ys"][-1] - 0.02 * W))[0]
        i = ok[0] if len(ok) else 0
        labs.append([name, xv[i] - 0.006 * W, L[i, 1]])
    labs.sort(key=lambda t: -t[2]); dmin = 0.03 * W                  # keep labels that start close together apart
    for _ in range(20):
        for a_, b_ in zip(labs, labs[1:]):
            if abs(a_[1] - b_[1]) < 0.05 * W and a_[2] - b_[2] < dmin:
                m = 0.5 * (a_[2] + b_[2]); a_[2] = m + 0.5 * dmin; b_[2] = m - 0.5 * dmin
    for name, xl, yl in labs:
        ax.text(xl, yl, name, ha="right", va="center", fontsize=11, fontweight="bold", color=INK,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(x0, x0 + ncopy * per); ax.set_ylim(F["ys"][0], F["ys"][-1]); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.set_title(label_txt, loc="left", fontsize=12.5, fontweight="bold", color=INK, pad=6)
    return im


def run_radius(grid, r_mm, where):
    F = trim(periodic_field(grid, r_mm), up=14.0, down=15.0)
    # the air arriving, averaged along the top row (pressure reference); loss against still room air
    top = np.isfinite(F["w"][-3:]).all(0)
    w_up = float(np.nanmean(F["w"][-3:][:, top])); p_up = float(np.nanmean(F["p"][-3:][:, top]))
    F["loss"] = 0.5 * RHO * (OMZ * r_mm * 1e-3) ** 2 - (F["p"] + 0.5 * RHO * F["w"] ** 2)
    loss_up = float(np.nanmedian(F["loss"][-3:][:, top]))
    xs0, y0 = seeds(F)
    lines = trace(F, xs0, y0)
    xb0, xb1, yb0, yb1 = blade_box(F)
    picks = pick(F, lines, xb0, xb1)
    F["yb"] = (yb0, yb1)

    # ---- figure
    ncopy = 2
    gap = F["per"] - (xb1 - xb0)
    x0 = xb1 - F["per"] + 0.45 * gap if gap > 4 else xb0 - 0.1 * F["per"]
    wfig = 13.0; mapw = 10.6 / 13.0
    h_map = (F["ys"][-1] - F["ys"][0]) / (ncopy * F["per"]) * 10.6
    fig = plt.figure(figsize=(wfig, 3 * h_map + 5.4), dpi=130)
    H = fig.get_figheight()
    top_ = 1 - 1.3 / H; gap = 0.5 / H; hm = h_map / H
    axes = [fig.add_axes([0.035, top_ - (i + 1) * hm - i * gap, mapw, hm]) for i in range(3)]
    vmax_w = float(np.nanpercentile(F["w"], 99.5))
    dp = F["p"] - p_up; lim = float(np.nanpercentile(np.abs(dp), 99))
    lossmax = float(np.nanpercentile(F["loss"], 99.5))
    specs = [(F["w"], SPEED, plt.Normalize(0.35 * w_up, vmax_w), "Speed relative to the blade", "m/s"),
             (dp, PRESS, TwoSlopeNorm(0, -lim, lim), "Pressure", "Pa"),
             (F["loss"], LOSS, plt.Normalize(0, lossmax), "Energy lost, compared with still room air  (white: none)", "Pa")]
    for ax, (Z, cm, nm, t, unit) in zip(axes, specs):
        im = draw_map(ax, F, Z, cm, nm, lines, picks, x0, ncopy, t)
        pos = ax.get_position(); cax = fig.add_axes([pos.x1 + 0.012, pos.y0 + 0.1 * pos.height, 0.012, 0.8 * pos.height])
        cb = fig.colorbar(im, cax=cax); cb.outline.set_visible(False); cb.set_label(unit, color="#444")
    # ---- along the three marked streamlines
    y_lp = 1.05 / H; h_lp = (top_ - 3 * hm - 2 * gap - 0.85 / H) - y_lp
    lp = [fig.add_axes([0.035 + i * 0.315 + (0.03 if i == 0 else 0.0), y_lp, 0.265, h_lp]) for i in range(3)]
    rows = []
    for ax, (name, desc, (k, L, _)) in zip(lp, picks):
        x = L[:, 0]; y = L[:, 1]
        w = sample(F, x, y, "w"); p_ = sample(F, x, y, "p")
        dist = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        dyn = 0.5 * RHO * (w ** 2 - w[0] ** 2); dps = p_ - p_[0]          # change from where the line starts
        xx = x + k * F["per"]
        beside = (y >= yb0) & (y <= yb1)
        if beside.any():
            ax.axvspan(dist[beside].min(), dist[beside].max(), color="#eef1f5", lw=0, label="in the blade row")
        ax.axhline(0, color="#999", lw=0.8)
        ax.plot(dist, dps, color="#257de0", lw=2, label="pressure")
        ax.plot(dist, dyn, color="#e76624", lw=2, label="½ρW²")
        ax.plot(dist, dps + dyn, color=INK, lw=2.2, label="p + ½ρW²")
        ax.set_title(f"Line {name}, {desc}", loc="left", fontsize=11, fontweight="bold", color=INK, pad=6)
        ax.set_xlabel("distance along the streamline, mm"); ax.grid(color=GRIDC, lw=0.7); ax.set_axisbelow(True)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
        if name == "A":
            ax.set_ylabel("change from the line's start, Pa")
        rows.append((name, dist, xx, y, w, p_, dps + dyn))
    lo = min(a.get_ylim()[0] for a in lp); hi = max(a.get_ylim()[1] for a in lp)
    for a in lp:
        a.set_ylim(lo, hi)
    hnd, lab = lp[0].get_legend_handles_labels()
    fig.legend(hnd, lab, loc="lower center", bbox_to_anchor=(0.5, 0.12 / H), ncol=4, frameon=False, fontsize=10.5)
    fig.text(0.035, 1 - 0.32 / H, f"Air past the blades, r = {r_mm:g} mm ({where})", fontsize=17, fontweight="bold", va="top")
    fig.text(0.035, 1 - 0.74 / H, f"{DIRTXT}.  Air goes down the page; the blades move left.", fontsize=11, color="#444", va="top")
    base = os.path.join(OUT, f"{TAG}_r{r_mm:g}")
    fig.savefig(base + ".png", facecolor="white"); plt.close(fig)

    # ---- data
    with open(base + "_streamlines.csv", "w") as f:
        f.write("# streamlines of the air relative to the blade, r = %g mm, %s. x, y as drawn (mm; air goes -y); "
                "s_mm = r*theta, z_mm in the fan frame; W = speed relative to the blade (m/s, incl. radial part); "
                "p = pressure (Pa, 0 = still room air); p0rel = p + 0.5*1.2*W^2 (Pa); loss = 0.5*1.2*(omega r)^2 - p0rel "
                "(Pa, energy lost compared with still room air)\n" % (r_mm, DIRTXT))
        f.write("line,mark,x_mm,y_mm,s_mm,z_mm,W_ms,p_Pa,p0rel_Pa,loss_Pa\n")
        rot = 0.5 * RHO * (OMZ * r_mm * 1e-3) ** 2
        marks = {id(L): name for name, _, (k, L, _) in picks}
        for n, L in enumerate(lines):
            w = sample(F, L[:, 0], L[:, 1], "w"); p_ = sample(F, L[:, 0], L[:, 1], "p")
            for (x, y), a, b in zip(L[::3], w[::3], p_[::3]):
                f.write(f"{n},{marks.get(id(L), '')},{x:.3f},{y:.3f},{SIG * x:.3f},{TAU * y:.3f},{a:.4f},{b:.4f},{b + 0.5 * RHO * a * a:.4f},{rot - b - 0.5 * RHO * a * a:.4f}\n")
    f4 = lambda a: np.asarray(a, dtype=np.float32)
    np.savez_compressed(base + "_field.npz", x_mm=f4(F["xs"]), y_mm=f4(F["ys"]), Wx=f4(F["wx"]), Wy=f4(F["wy"]), W=f4(F["w"]),
                        p=f4(F["p"]), p0rel=f4(F["p"] + 0.5 * RHO * F["w"] ** 2), loss=f4(F["loss"]), blade=F["solid"], note=np.array(
                            "one blade passage, periodic in x with period %.3f mm; x, y as drawn (air goes -y); NaN in the blade"
                            % F["per"]))
    res = dict(r_mm=r_mm, passage_mm=F["per"], w_arriving_ms=w_up, w_max_ms=float(np.nanmax(F["w"])),
               p_min_Pa=float(np.nanmin(dp)), p_max_Pa=float(np.nanmax(dp)), loss_arriving_Pa=loss_up)
    for name, dist, xx, y, w, p_, tot in rows:
        res[f"line_{name}"] = dict(w_max_ms=float(w.max()), p_min_Pa=float(p_.min() - p_up),
                                   bernoulli_total_change_Pa=float(tot[-1] - tot[0]))
    print(json.dumps(res))
    return res


def main():
    grid = read_grid()
    only = [float(a) for a in sys.argv[1:] if a.replace(".", "").isdigit()]
    out = {}
    for r_mm, where in RADII:
        if only and r_mm not in only:
            continue
        out[f"{r_mm:g}"] = run_radius(grid, r_mm, where)
    if not only:
        json.dump(out, open(os.path.join(OUT, f"{TAG}_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

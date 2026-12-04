#!/usr/bin/env python3
"""Builder B, step 4: the figure (fig_thrust_xfoil_b.png) from results.json."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import *

RES = json.load(open(os.environ.get('XFB_RESULTS', os.path.join(HERE, 'results.json'))))
OUT = os.environ.get('XFB_FIG', os.path.join(HERE, 'fig_thrust_xfoil_b.png'))

# colours: three categorical slots of the validated reference palette (blue / orange / aqua pass the
# all-pairs colour-vision checks); every series is also labelled directly, text stays in ink colours
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'
INK, INK2, GRID, BAND = '#191919', '#666666', '#e6e6e6', '#f1f1f1'
plt.rcParams.update({'font.size': 12, 'font.family': 'DejaVu Sans', 'axes.edgecolor': '#bdbdbd',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.titlesize': 13, 'axes.titleweight': 'bold', 'axes.titlecolor': INK})

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 12.2), dpi=150, facecolor='white')
for ax in (ax1, ax2):
    ax.set_facecolor('white')
    ax.grid(True, color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
ring = dict(markeredgecolor='white', markeredgewidth=2)

# ------------------------------------------------------------------ panel 1: thrust against flow
import matplotlib.patheffects as pe
HALO = [pe.withStroke(linewidth=3.5, foreground='white')]


def note(ax, text, xy, dx=0, dy=0, ha='left', va='center', size=10.5, color=INK, **kw):
    t = ax.annotate(text, xy, xytext=(dx, dy), textcoords='offset points', ha=ha, va=va, color=color,
                    fontsize=size, zorder=9, **kw)
    t.set_path_effects(HALO)
    return t


tq = RES['thrust_vs_flow']
q = np.array([t['cfm'] for t in tq]); T = np.array([t['thrust_N'] for t in tq])
ymax = 1.18 * T.max(); ymin = -0.22 * T.max()
ax1.axhline(0, color='#bdbdbd', lw=1.0, zorder=1)
qq = np.linspace(0, 500, 501)
va = qq / CFM / A_ANN
flow_at = lambda kp, y: np.sqrt(y / (RHO * kp * A_ANN)) * A_ANN * CFM       # flow where a need curve reaches y
for n, kp in enumerate((0.5, 1.18, 2.0)):
    need = RHO * kp * va ** 2 * A_ANN
    m = need <= ymax
    ax1.plot(qq[m], need[m], color=ORANGE, lw=2, solid_capstyle='round', zorder=3,
             label='Thrust the air needs,  T = ρ k$_p$ v$_a^2$ × 0.0299 m²  (k$_p$ on the curves)' if n == 0 else None)
# direct labels of the three need curves, each in free space next to its curve
y2 = 0.93 * ymax
note(ax1, 'k$_p$ = 2.0\nfree rotor', (flow_at(2.0, y2), y2), dx=-8, ha='right', va='center')
note(ax1, 'k$_p$ = 1.18\npropeller in a hole', (flow_at(1.18, y2), y2), dx=14, ha='left', va='center')
y05 = RHO * 0.5 * (va[-1]) ** 2 * A_ANN
note(ax1, 'k$_p$ = 0.50  duct-like', (500, y05), dx=-4, dy=7, ha='right', va='bottom')
ax1.plot(q, T, color=BLUE, lw=2.4, solid_capstyle='round', zorder=4,
         label='Blade thrust, XFOIL strip sum (uniform axial flow, no swirl)')
ops = RES['operating_points']
ax1.plot([o['cfm'] for o in ops], [o['thrust_N'] for o in ops], 'o', color=BLUE, ms=10, zorder=6, **ring,
         label='Operating points: every annulus balanced, with swirl')
cf = RES['with_cfd_inflow']
ax1.plot([176], [cf['thrust_N']], 's', color=BLUE, ms=9, zorder=6, **ring,
         label='XFOIL polars fed with the CFD inflow (176 CFM)')
ax1.plot([176], [cf['cfd_blade_thrust_N']], 'D', color=AQUA, ms=9, zorder=7, **ring,
         label='CFD blade thrust (176 CFM, 0.467 N)')
note(ax1, 'CFD  %.2f N' % cf['cfd_blade_thrust_N'], (176, cf['cfd_blade_thrust_N']), dx=-11, ha='right')
note(ax1, 'XFOIL with CFD inflow  %.2f N' % cf['thrust_N'], (176, cf['thrust_N']), dx=-11, ha='right')
for o in ops:
    note(ax1, '%.0f CFM, %.2f N' % (o['cfm'], o['thrust_N']), (o['cfm'], o['thrust_N']), dx=11, dy=-1, ha='left')
qz = RES['zero_thrust_flow_cfm']
if qz:
    note(ax1, 'blade thrust zero at %.0f CFM' % qz, (qz, 0), dx=34, dy=-22, ha='left', va='center',
         arrowprops=dict(arrowstyle='-', color=INK2, lw=0.8, shrinkA=2, shrinkB=3))
note(ax1, 'static %.2f N' % T[0], (0, T[0]), dx=8, dy=9, ha='left', va='bottom')
ax1.set_xlim(0, 500); ax1.set_ylim(ymin, ymax)
ax1.set_xlabel('Flow through one impeller (CFM)')
ax1.set_ylabel('Thrust on the six blades (N)')
ax1.set_title('Blade thrust from XFOIL section polars against flow, 1250 rpm', loc='left')
ax1.legend(loc='upper center', bbox_to_anchor=(0.5, -0.15), frameon=False, fontsize=10, labelcolor=INK, ncol=1,
           handlelength=2.2)

# ------------------------------------------------------------------ panel 2: dT/dr against radius
rr = np.array(RES['section_loads']['r_mm'])
dT = np.array(RES['section_loads']['cfd_inflow']['dT_dr'], float)
raw = cf['cfd_raw']
rc = np.array(raw['r_mm']); fz = np.array(raw['dFz_dr'])
rev = cf.get('reversed_flow_from_r_mm')
lo2 = min(dT.min(), fz.min(), 0.0); hi2 = max(dT.max(), fz.max())
span = hi2 - lo2
if rev:
    ax2.axvspan(rev, 105.4, color=BAND, zorder=0.5, lw=0)
    note(ax2, 'CFD: axial flow reversed\noutside r = %.0f mm' % rev, (rev, hi2 + 0.13 * span), dx=-6, ha='right', va='center',
         size=10, color=INK2)
ax2.axhline(0, color='#bdbdbd', lw=1.0, zorder=1)
ax2.plot(rc, fz, color=AQUA, lw=2.4, solid_capstyle='round', zorder=3,
         label='CFD: pressure force on the blades (total %.2f N)' % cf['cfd_blade_thrust_N'])
ax2.plot(rr, dT, color=BLUE, lw=2.4, solid_capstyle='round', zorder=4,
         label='XFOIL polars with the CFD inflow at each radius (total %.2f N)\n'
               'saw-tooth: neighbouring sections land on different XFOIL solution branches' % cf['thrust_N'])
ax2.set_xlim(38, 108)
ax2.set_ylim(lo2 - 0.06 * span, hi2 + 0.22 * span)
ax2.set_xlabel('Radius (mm)')
ax2.set_ylabel('Thrust per unit radius, six blades (N/m)')
ax2.set_title('Where along the blade the thrust is made (CFD inflow, net flow 176 CFM)', loc='left')
ax2.legend(loc='upper center', bbox_to_anchor=(0.5, -0.15), frameon=False, fontsize=10, labelcolor=INK, ncol=1,
           handlelength=2.2)
i = int(np.argmin(np.abs(rr - 86.0)))
note(ax2, 'XFOIL', (rr[i], dT[i]), dx=-12, dy=8, ha='right', va='bottom')
j = int(np.argmin(np.abs(rc - 72.5)))
note(ax2, 'CFD', (rc[j], fz[j]), dx=-4, dy=9, ha='right', va='bottom')
fig.tight_layout(h_pad=1.6)
fig.savefig(OUT, dpi=150, facecolor='white')
print('written', OUT)

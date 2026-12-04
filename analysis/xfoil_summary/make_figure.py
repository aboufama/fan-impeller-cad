#!/usr/bin/env python3
"""Put the two independent XFOIL strip estimates (analysis/xfoil_a, analysis/xfoil_b) side by side:
summary.json with the headline numbers of both, and the figure deliverables/airflow/xfoil_thrust.png."""
import json, os
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
A = json.load(open(os.path.join(HERE, '..', 'xfoil_a', 'results.json')))
B = json.load(open(os.path.join(HERE, '..', 'xfoil_b', 'results.json')))
AREA = A['meta']['annulus_area_m2']; RHO = 1.2; CFM = 2118.88
CLOSURES = [(0.5, 'duct-like'), (1.18, 'propeller in a hole'), (2.0, 'free rotor')]

def op(res, kp):
    for o in res['operating_points']:
        if abs(o['k_p'] - kp) < 1e-6 and not o.get('tip_loss', False): return o
    raise KeyError(kp)

def at(res, q): return res['thrust_at'][str(q)]

S = {'what': 'XFOIL strip estimate of the blade thrust of one impeller at 1250 rpm: two independent builds',
     'sections_per_blade': {'A': A['meta']['n_sections_per_blade'], 'B': B['meta']['n_sections_per_blade']},
     'static_thrust_N': {'A': A['static_thrust_N'], 'B': B['static_thrust_N']},
     'zero_thrust_flow_cfm': {'A': A['zero_thrust_flow_cfm'], 'B': B['zero_thrust_flow_cfm']},
     'thrust_at_uniform_flow_N': {str(q): {'A': at(A, q)['thrust_N'], 'B': at(B, q)['thrust_N']} for q in (0, 175, 200, 435)},
     'shaft_power_at_uniform_flow_W': {str(q): {'A': at(A, q)['shaft_power_W'], 'B': at(B, q)['shaft_power_W']} for q in (0, 175, 200, 435)},
     'operating_points': [{'k_p': kp, 'closure': name,
                           'A': {k: op(A, kp)[k] for k in ('cfm', 'thrust_N', 'shaft_power_W')},
                           'B': {k: op(B, kp)[k] for k in ('cfm', 'thrust_N', 'shaft_power_W')}} for kp, name in CLOSURES],
     'with_cfd_inflow': {'A': {k: A['with_cfd_inflow'][k] for k in ('thrust_N', 'torque_Nm')},
                         'B': {k: B['with_cfd_inflow'][k] for k in ('thrust_N', 'torque_Nm')},
                         'cfd': {'thrust_N': A['with_cfd_inflow']['cfd_blade_thrust_N'], 'torque_Nm': A['with_cfd_inflow']['cfd_blade_torque_Nm'],
                                 'net_flow_cfm': 176.0}},
     'published_per_impeller_cfm': 435.0}
json.dump(S, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1)

# ------------------------------------------------------------------ figure
INK = '#14181d'; INK2 = '#48525e'; INK3 = '#6b7582'; RULE = '#dfe4e9'
BLUE = '#257de0'; BLUE2 = '#0f4a96'; ORANGE = '#e76624'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10.5, 'axes.edgecolor': INK3, 'axes.linewidth': 0.8,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.labelcolor': INK, 'text.color': INK})
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(8.2, 11.4), dpi=200, gridspec_kw={'height_ratios': [1.25, 1], 'hspace': 0.72})
for a in (ax, ax2):
    a.grid(True, color=RULE, lw=0.8); a.set_axisbelow(True)
    for s in ('top', 'right'): a.spines[s].set_visible(False)

# --- top: thrust against flow
q = np.linspace(0, 500, 201); va = q / CFM / AREA
for kp, name in CLOSURES:
    need = RHO * kp * va ** 2 * AREA
    ax.plot(q, need, color=INK3, lw=1.3, ls=(0, (5, 3)))
LBL = {0.5: (468, 'duct-like'), 1.18: (340, 'propeller\nin a hole'), 2.0: (262, 'free\nrotor')}
for kp, (x, t) in LBL.items():
    ax.text(x, RHO * kp * (x / CFM / AREA) ** 2 * AREA, t, color=INK2, fontsize=9.5, ha='center', va='center', linespacing=1.15,
            bbox=dict(fc='white', ec='none', pad=1.5), zorder=3)
qa = np.array([p['cfm'] for p in A['thrust_vs_flow']]); ta = np.array([p['thrust_N'] for p in A['thrust_vs_flow']])
qb = np.array([p['cfm'] for p in B['thrust_vs_flow']]); tb = np.array([p['thrust_N'] for p in B['thrust_vs_flow']])
ax.axhline(0, color=INK3, lw=0.9)
ax.plot(qb, tb, color=BLUE, lw=2.2, label='Blade thrust, XFOIL strips, build B (260 sections per blade)')
ax.plot(qa, ta, color=BLUE2, lw=1.6, ls=(0, (2, 1.6)), label='Blade thrust, XFOIL strips, build A (240 sections per blade)')
ax.plot([], [], color=INK3, lw=1.3, ls=(0, (5, 3)), label='Thrust the air needs at that flow, for three kinds of housing')
first = True
for kp, name in CLOSURES:
    oa, ob = op(A, kp), op(B, kp)
    ax.plot([oa['cfm'], ob['cfm']], [oa['thrust_N'], ob['thrust_N']], ls='none', marker='o', ms=7.5, mfc='white', mec=BLUE, mew=2,
            label='Balanced operating points of both builds (every ring of the blade in balance, with swirl)' if first else None, zorder=6)
    first = False
    lo, hi = sorted([oa['cfm'], ob['cfm']])
    off, ha, va = {0.5: ((0, -11), 'center', 'top'), 1.18: ((9, -5), 'left', 'top'), 2.0: ((-10, 7), 'right', 'bottom')}[kp]
    ax.annotate('%.0f–%.0f' % (lo, hi), ((oa['cfm'] + ob['cfm']) / 2, (oa['thrust_N'] + ob['thrust_N']) / 2), xytext=off,
                textcoords='offset points', ha=ha, va=va, fontsize=9.0, color=INK)
ax.plot([176], [S['with_cfd_inflow']['cfd']['thrust_N']], ls='none', marker='D', ms=7.5, color=ORANGE, mec='white', mew=1.2,
        label='Flow simulation: 176 CFM, 0.47 N pressure force on the blades', zorder=7)
ax.annotate('simulation', (176, S['with_cfd_inflow']['cfd']['thrust_N']), xytext=(-9, -1), textcoords='offset points', ha='right', va='center', fontsize=9.5, color=INK)
z = (A['zero_thrust_flow_cfm'], B['zero_thrust_flow_cfm'])
ax.annotate('blade thrust falls to zero\nat %.0f–%.0f CFM' % (min(z), max(z)), (np.mean(z), 0), xytext=(292, -0.30), fontsize=9.5,
            ha='right', va='center', arrowprops=dict(arrowstyle='-', color=INK3, lw=0.8, shrinkB=3))
ax.axvline(435, color=INK3, lw=0.9, ls=(0, (1, 2)))
ax.text(439, -0.62, 'published:\n435 CFM\nper impeller', fontsize=9.5, color=INK2, ha='left', va='center', linespacing=1.15)
ax.set_xlim(0, 500); ax.set_ylim(-1.45, 1.5)
ax.set_xlabel('Air flow through one impeller (CFM)'); ax.set_ylabel('Thrust on the six blades (N)')
ax.set_title('Blade thrust from XFOIL section data against air flow, 1250 RPM', loc='left', fontsize=12, fontweight='bold', pad=10)
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.135), frameon=False, fontsize=9.3, ncol=1, handlelength=2.6, labelcolor=INK)

# --- bottom: where along the blade the thrust is made, with the simulation's inflow
cr = np.array(B['with_cfd_inflow']['cfd_raw']['r_mm']); cf = np.array(B['with_cfd_inflow']['cfd_raw']['dFz_dr'])
ra = np.array(A['with_cfd_inflow']['per_section']['r_mm']); da = np.array(A['with_cfd_inflow']['per_section']['dT_dr_N_per_m'])
rb = np.array(B['section_loads']['r_mm']); db = np.array(B['section_loads']['cfd_inflow']['dT_dr'])
rev = A['with_cfd_inflow']['reversed_flow_below_blades_from_r_mm']
ax2.axvspan(rev, 105.4, color='#eef1f4', lw=0)
ax2.text((rev + 105.4) / 2, 37.2, 'simulation:\nair flows\nback below\nthe blades', fontsize=9, color=INK2, ha='center', va='top', linespacing=1.15)
ax2.plot(rb, db, color=BLUE, lw=1.8, label='XFOIL strips fed with the simulation\'s flow (mean of the planes above and below\nthe blades), build B (total %.2f N)' % B['with_cfd_inflow']['thrust_N'])
ax2.plot(ra, da, color=BLUE2, lw=1.4, ls=(0, (2, 1.6)), label='The same, build A (total %.2f N)' % A['with_cfd_inflow']['thrust_N'])
ax2.plot(cr, cf, color=ORANGE, lw=2.2, label='Flow simulation: pressure force on the blades (total %.2f N)' % S['with_cfd_inflow']['cfd']['thrust_N'])
ax2.set_xlim(38, 108); ax2.set_ylim(0, 38)
ax2.set_xlabel('Radius (mm)'); ax2.set_ylabel('Thrust per metre of radius, six blades (N/m)')
ax2.set_title('Thrust along the blade at 176 CFM: an open difference', loc='left', fontsize=12, fontweight='bold', pad=10)
ax2.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), frameon=False, fontsize=9.3, ncol=1, handlelength=2.6, labelcolor=INK)
out = os.path.join(ROOT, 'deliverables', 'airflow', 'xfoil_thrust.png')
fig.savefig(out, bbox_inches='tight', facecolor='white'); print('saved', os.path.normpath(out))
print(json.dumps({k: S[k] for k in ('static_thrust_N', 'zero_thrust_flow_cfm')}))

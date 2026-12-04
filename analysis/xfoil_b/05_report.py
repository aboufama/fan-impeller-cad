#!/usr/bin/env python3
"""Builder B, step 5: report.md (two pages) written from results.json and sections_b.json, so that every
number in the report is the number in results.json."""
import json, os
import numpy as np
from common import *

R = json.load(open(os.environ.get('XFB_RESULTS', os.path.join(HERE, 'results.json'))))
S = json.load(open(os.path.join(HERE, 'sections_b.json')))['sections']
OUT = os.environ.get('XFB_REPORT', os.path.join(HERE, 'report.md'))
X = R['xfoil']; cf = R['with_cfd_inflow']; ops = R['operating_points']; sen = R['sensitivities']
ta = R['thrust_at']; sh = R['thrust_share_by_polar_source']; cmp_ = R.get('compare_with_sections_json', {})
core = [s for s in S if 41.5 < s['r_mm'] < 104.4]
tip = [s for s in S if s['r_mm'] >= 104.4]; root = [s for s in S if s['r_mm'] <= 41.5]
rr = np.array(R['section_loads']['r_mm'])


def at(rmm):
    i = int(np.argmin([abs(s['r_mm'] - rmm) for s in S]))
    s = S[i]; t = R['sections'][i]
    return (f"| {s['r_mm']:.0f} | {s['chord_mm']:.1f} | {s['pitch_deg']:.1f} | {s['thickness_mm']:.2f} | "
            f"{100 * s['camber_pos_max_frac']:.1f} | {s['solidity']:.2f} | {t['Re_lo'] / 1e3:.0f}-{t['Re_hi'] / 1e3:.0f} |")


def pct(key, *kinds):
    return 100 * sum(sh[key][k] for k in kinds)


def srow(name, key):
    if key not in sen:
        return None
    v = sen[key]
    return (f"| {name} | {v['static_thrust_N']:.2f} | {v['thrust_175_N']:.2f} | {v['zero_thrust_flow_cfm']:.0f} | "
            + ' | '.join(f"{v['op_kp%g' % k]['cfm']:.0f} / {v['op_kp%g' % k]['thrust_N']:.2f}" for k in (0.5, 1.18, 2.0))
            + f" | {v['cfd_inflow']['thrust_N']:.2f} |")


def outer_share(secs, r0=95.0):
    dT = np.array(secs['dT_dr'], float); dr = np.array([s['dr_mm'] for s in S]) * 1e-3
    return 100 * (dT[rr >= r0] * dr[rr >= r0]).sum() / (dT * dr).sum()


aos = cf['angle_of_attack_sensitivity']
L = []
A = L.append
A('# XFOIL strip estimate of the impeller thrust (builder B)')
A('')
A(f"One impeller, {RPM:.0f} rpm, rho {RHO} kg/m3, nu {NU:g} m2/s. Blade-element sum over **{R['meta']['n_sections_per_blade']} sections per blade**, "
  "each with its own XFOIL 6.99 polars; no tip loss and no cascade correction in the headline. "
  "`python3 run_all.py` reproduces everything; numbers and per-section tables: `results.json`; figure: `fig_thrust_xfoil_b.png`.")
A('')
A('## Method')
A('')
A(f"**Sections.** `deliverables/fan.stl` is cut with {len(S)} cylinders ({S[0]['dr_mm']:.3f} mm strips, 39.9 to 105.4 mm) by an own triangle/cylinder "
  f"intersection and unrolled; the six blades agree within {max(s['six_blade_outline_maxdev_mm'] for s in S):.2f} mm. "
  "Chord line: through the centres of circles fitted to the two rounded edges (leading edge = high-z end); pitch = its angle to the plane of rotation. "
  "Mid-line: degree-8 polynomial through the mean of the two faces; thickness normal to it.")
A('')
A('| r mm | chord mm | pitch deg | thickness mm | camber % | solidity | Re, thousand |')
A('|---|---|---|---|---|---|---|')
for rm in (42, 55, 70, 85, 100):
    A(at(rm))
A('')
if 'rows' in cmp_:
    A(f"Check against `analysis/sections.json` (opened after this table was final, {len(cmp_['rows'])} radii): chord {cmp_['mean_d_chord_mm']:+.2f} mm "
      f"(largest {cmp_['max_abs_d_chord_mm']:.2f}), pitch {cmp_['mean_d_pitch_deg']:+.2f} deg (largest {cmp_['max_abs_d_pitch_deg']:.2f}), thickness "
      f"{100 * (np.mean([q['thickness_b_mm'] / q['thickness_ref_mm'] for q in cmp_['rows'] if q['thickness_ref_mm']]) - 1):+.0f} %. "
      "The pitch offset is one of chord-line definition on 1 mm edge radii and does not enter the thrust (XFOIL coordinates and pitch share one frame).")
    A('')
A("**Profile given to XFOIL.** Mid-line plus the measured thickness. Leading edge: semicircle of radius t/2, as built "
  f"(reconstruction within {np.median([s['recon_as_built_maxdev_mm'] for s in core]):.2f} mm of the STL outline, median). "
  "Trailing edge: the real full round is a blunt base XFOIL cannot treat; it is replaced by a linear taper over the last 4 thicknesses "
  "to a 0.2 % chord gap at x/c = 1, so base drag is missing.")
A('')
A(f"**Polars.** Ncrit 5, free transition, 160 panels, alpha -14 to +20 deg in 0.25 deg steps, marched both ways from a converged start. "
  "Two polars per section, Re = U c/nu and sqrt(U^2 + 7^2) c/nu (XFOIL cannot change Re inside a stored polar), "
  f"interpolated in log Re at the actual W c/nu ({X['reynolds_min'] / 1e3:.0f} 000 to {X['reynolds_max'] / 1e3:.0f} 000). "
  f"Converged: {100 * X['converged_fraction_of_nominal_grid']:.1f} % of {X['points_nominal_grid']} points, {100 * X['converged_fraction_in_working_range']:.1f} % inside the angles used, "
  f"{100 * X['converged_fraction_in_operating_band']:.1f} % in the band of the operating points. No coefficient is invented: gaps of at most 2 deg between converged neighbours are bridged "
  f"linearly and flagged; the {X['polars_with_a_hole_longer_than_2deg']} polars with a longer hole (up to {X['longest_gap_between_converged_neighbours_deg']:.2f} deg) take, there, the converged values "
  "of the neighbouring sections, flagged separately. Beyond the last converged angle the end value blends over 4 deg into "
  "Hoerner's separated plate, C_N = 1/(0.222 + 0.283/|sin a|). The packaged XFOIL crashes (SIGFPE) with graphics off; the shim `nofpe.c` cures that. "
  "Hung XFOIL points are killed by a wall-clock watchdog, so a fresh polar run repeats within the scatter shown below, not digit for digit.")
A('')
A('## Numbers')
A('')
A('| uniform axial flow, no swirl | 0 CFM | 175 CFM | 200 CFM | 435 CFM |')
A('|---|---|---|---|---|')
A('| blade thrust N | ' + ' | '.join(f"**{ta[q]['thrust_N']:.2f}**" for q in ('0', '175', '200', '435')) + ' |')
A('| shaft power W | ' + ' | '.join(f"{ta[q]['shaft_power_W']:.1f}" for q in ('0', '175', '200', '435')) + ' |')
A('| of it on converged XFOIL points % | ' + ' | '.join(f"{pct('prescribed_%s_cfm' % q, 'xfoil_converged'):.0f}" for q in ('0', '175', '200', '435')) + ' |')
A('')
A(f"Blade thrust falls to zero at **{R['zero_thrust_flow_cfm']:.0f} CFM**. The static value is "
  f"{pct('prescribed_0_cfm', 'flat_plate', 'blend_to_flat_plate'):.0f} % plate model: at zero flow the angle of attack equals the pitch, beyond XFOIL's range on most of the span.")
A('')
A('| balanced annuli, with swirl | k_p | flow CFM | thrust N | shaft W | CFM, all variants | N, all variants | tip loss: CFM / N |')
A('|---|---|---|---|---|---|---|---|')
short = {0.5: 'duct-like', 1.18: 'propeller in a hole', 2.0: 'free rotor'}
for o in ops:
    tl = o['with_prandtl_tip_loss']
    A(f"| {short.get(o['k_p'], o['closure'])} | {o['k_p']:.2f} | **{o['cfm']:.0f}** | **{o['thrust_N']:.2f}** | {o['shaft_power_W']:.1f} | "
      f"{o['cfm_low']:.0f}-{o['cfm_high']:.0f} | {o['thrust_low_N']:.2f}-{o['thrust_high_N']:.2f} | {tl['cfm']:.0f} / {tl['thrust_N']:.2f} |")
A('')
A(f"**With the CFD inflow** (mean of the planes above and below the blades, 176 CFM) the XFOIL polars give **{cf['thrust_N']:.2f} N** and "
  f"{cf['torque_Nm']:.4f} N m; the simulation has {cf['cfd_blade_thrust_N']:.3f} N and {cf['cfd_blade_torque_Nm']:.4f} N m. Thrust by radius, XFOIL / CFD in N: "
  + '; '.join(f"{b['r_from_mm']:.0f}-{b['r_to_mm']:.0f} mm {b['xfoil_thrust_N']:.3f} / {b['cfd_thrust_N']:.3f}" for b in cf['bands']) + '. '
  f"The CFD axial flow is reversed outside r = {cf['reversed_flow_from_r_mm']:.0f} mm; there the inflow angle is negative and the polar is read at alpha = pitch - phi > pitch "
  f"({cf['thrust_from_reversed_region_N']:.2f} N of the total). All angles of attack shifted by -1 / +1 deg: {aos['-1_deg']['thrust_N']:.2f} / {aos['+1_deg']['thrust_N']:.2f} N.")
A('')
A('## Sensitivities (one thing changed at a time)')
A('')
A('| variant | static N | 175 CFM N | zero-thrust CFM | k_p 1.18: CFM / N | CFD inflow N |')
A('|---|---|---|---|---|---|')
for name, key in (('baseline (all)', 'baseline_all_sections'),
                  ('10th: baseline', 'baseline_on_every_10th_section'),
                  ('10th: Ncrit 9', 'ncrit_9_on_every_10th_section'),
                  ('10th: tripped', 'fully_turbulent_xtr_0.05_on_every_10th_section'),
                  ('gaps held low', 'gaps_hold_lower_angle_neighbour'),
                  ('gaps held high', 'gaps_hold_higher_angle_neighbour'),
                  ('branch: upper', 'solution_branch_upper_envelope_within_1mm'),
                  ('branch: lower', 'solution_branch_lower_envelope_within_1mm'),
                  ('Re: low only', 'reynolds_low_level_only'),
                  ('Re: high only', 'reynolds_high_level_only'),
                  ('cascade factor', 'weinig_cascade_factor_on_cl')):
    if key not in sen:
        continue
    v = sen[key]
    A(f"| {name} | {v['static_thrust_N']:.2f} | {v['thrust_175_N']:.2f} | {v['zero_thrust_flow_cfm']:.0f} | "
      f"{v['op_kp1.18']['cfm']:.0f} / {v['op_kp1.18']['thrust_N']:.2f} | {v['cfd_inflow']['thrust_N']:.2f} |")
A('')
chk = [(n_, sen[k_]) for n_, k_ in (('baseline', 'baseline_on_the_5_check_sections'), ('240 panels', 'check_240_panels_on_5_sections'),
                                    ('2:1 elliptic nose', 'check_elliptic_nose_2to1_on_5_sections'),
                                    ('tail taper over 2 thicknesses', 'check_tail_taper_2_thicknesses_on_5_sections')) if k_ in sen]
t = ''
if len(chk) > 1:
    t = ('On 5 check sections the thrust at 175 CFM is ' + ', '.join(f"{v['thrust_175_N']:.2f} ({n_})" for n_, v in chk) + ' N. ')
A('"10th": every 10th section only; "tripped": XTR 0.05 on both sides. "Gaps held low / high": a short non-converged gap takes its lower- / higher-angle neighbour. '
  '"Branch": highest / lowest converged lift among the sections within 1 mm (see Limits). ' + t
  + f"Cascade: Cl times Weinig's flat-plate lattice factor ({min(t_['weinig_K'] for t_ in R['sections']):.2f} to {max(t_['weinig_K'] for t_ in R['sections']):.2f}), not the headline.")
A('')
A('## Limits')
A('')
prose = os.path.join(HERE, 'report_limits.md')
if os.path.exists(prose):
    t = open(prose).read().strip()
    kp118 = [o for o in ops if abs(o['k_p'] - 1.18) < 1e-6][0]
    b85 = [b_ for b_ in cf['bands'] if b_['r_from_mm'] >= 85.0 - 1e-6]
    t = t.format(x85=sum(b_['xfoil_thrust_N'] for b_ in b85), c85=sum(b_['cfd_thrust_N'] for b_ in b85),
                 n9=sen.get('ncrit_9_on_every_10th_section', {}).get('cfd_inflow', {}).get('thrust_N', float('nan')),
                 b10=sen['baseline_on_every_10th_section']['cfd_inflow']['thrust_N'],
                 gap118=pct('op_kp1.18', 'interpolated_short_gap'), gap2=pct('op_kp2', 'interpolated_short_gap'),
                 gap05=pct('op_kp0.5', 'interpolated_short_gap'),
                 outer_cfd=outer_share(R['section_loads']['cfd_inflow']),
                 outer_op=outer_share(R['section_loads']['operating_points']['kp1.18']),
                 q118=kp118['cfm'], t118=kp118['thrust_N'], tcfd=cf['thrust_N'], tsim=cf['cfd_blade_thrust_N'],
                 ratio=cf['thrust_N'] / cf['cfd_blade_thrust_N'], static_plate=pct('prescribed_0_cfm', 'flat_plate', 'blend_to_flat_plate'))
    A(t)
txt = '\n'.join(L)
open(OUT, 'w').write(txt + '\n')
print('written', OUT, len(txt.split()), 'words')

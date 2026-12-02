"""Assemble the deliverables: hub_profile.json, hub_overlay_NN.png, hub_section.png from the fitted solutions sol_F_*.pkl"""
import numpy as np, json, pickle, os, sys, time, cv2
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from fitlib4 import *
import scale as SC, strips_scale as SS, overlay as OV
import fitlib2
OUT = '/home/user/fan-cad/work/hub'
def load(tag): return pickle.load(open(f'{OUT}/sol_F_{tag}.pkl', 'rb'))
nom = load('nominal'); g = nom['g']; cams = nom['cams']
G_NOM = 6.0          # nominal bench level below the hub bottom-rim centre in photo 01 (mm): mean of the g=4 and g=8 cases
def scale_at(sol, gap): return SC.scale_from_rule(sol['cams']['01'], sol['g'], gap)[0]
s_nom = 0.5 * (scale_at(nom, 4) + scale_at(nom, 8))

def derived(gm):
    """derived quantities (model units) from the geometry dict"""
    dr = np.radians(gm['draft_deg']); rho = gm['rho']
    zt = -rho * (1 - np.sin(dr)); rc = gm['R_out'] - rho * np.cos(dr)
    d = dict(gm)
    d.update(r_bt=R_BT_GAUGE, z_wall_tangent=zt, r_annulus_outer=rc, r_bot=gm['R_out'] + (zt - gm['z_bot']) * np.tan(dr),
             boss_height=gm['z_bt'] - gm['z_f'], step_run=gm['r_rt'] - gm['r_rf'], floor_ring_width=gm['r_rf'] - gm['r_bb'], rim_width_total=gm['R_out'] - gm['r_rt'])
    return d
KEYS = ['R_out', 'r_bot', 'rho', 'draft_deg', 'z_bot', 'r_annulus_outer', 'r_rt', 'r_rf', 'z_f', 'r_bb', 'r_bt', 'z_bt', 'r_bore', 'boss_height', 'floor_ring_width', 'rim_width_total']
def mm(sol, gap=G_NOM):
    s = 0.5 * (scale_at(sol, 4) + scale_at(sol, 8)) if gap == G_NOM else scale_at(sol, gap)
    d = derived(sol['g']); return {k: (d[k] if k == 'draft_deg' else d[k] * s) for k in KEYS}, s
tags = ['nominal', 'free_noprior', 'f0.8H', 'f1.0H', 'f1.3H', 'v_rf_gneg', 'v_rf_min', 'v_rim1.0', 'v_nopts', 'v_ptsx3', 'v_scene_sets']
allmm = {}; allscale = {}
for t in tags:
    allmm[t], allscale[t] = mm(load(t))
nm = allmm['nominal']
# ---- formal covariance at the nominal solution
obs = {p: [fitlib2._feat(f['name'], f['kind'], f['pts'], f['sigma']) for f in nom['obs'][p]] for p in nom['obs']}
P = Fast2(obs, extra=dict(f_priors={'01': (1060.0, 0.075)})); P.phase0 = dict(nom['phc'])
xs = [g[n] for n in P.gfree]
for p in P.photos:
    P.R0[p] = cams[p].R @ rz(-nom['phc'][p]); xs += [np.log(cams[p].f), 0.0, 0.0] + list(cams[p].t)
xs += [nom['phc'][p] for p in P.photos[1:]] + list(np.asarray(nom['X']).ravel()); xs = np.array(xs)
P.layout(); P.assemble_index(xs); r0 = P.resid(xs); J = P.jac(xs)
act = np.nonzero(np.abs(J).sum(0) > 0)[0]
JtJ = J[:, act].T @ J[:, act]; cov = np.linalg.pinv(JtJ) * max(1.0, (r0 ** 2).sum() / (len(r0) - len(act)))
sig_formal = {n: float(np.sqrt(cov[list(act).index(i), list(act).index(i)])) for i, n in zip(P.i_g, P.gfree)}
sig_f_formal = {p: float(np.sqrt(cov[list(act).index(P.i_cam[p][0]), list(act).index(P.i_cam[p][0])])) for p in P.photos}
chi2red = float((r0 ** 2).sum() / (len(r0) - len(act)))
# ---- uncertainties: formal (+) spread over f modes / analysis variants (+) scale
SIG_SCALE = 0.018     # 1-sigma relative: bench gap +-4 mm (1.4 %), focal length / rule pose (1 %), rule homography (0.3 %)
def sig(k, is_len=True):
    vals = np.array([allmm[t][k] for t in tags]); spread = float(np.std(vals))
    fk = {'r_bot': 'R_out', 'r_annulus_outer': 'R_out', 'boss_height': 'z_bt', 'floor_ring_width': 'r_rf', 'rim_width_total': 'R_out', 'r_bt': None}.get(k, k)
    fo = sig_formal.get(fk, 0.0) * (s_nom if is_len else 1.0) if fk else 0.0
    sc = abs(nm[k]) * SIG_SCALE if is_len else 0.0
    return float(np.sqrt(spread ** 2 + fo ** 2 + sc ** 2)), dict(spread_over_variants=round(spread, 3), formal=round(fo, 3), scale=round(sc, 3), min=round(float(vals.min()), 3), max=round(float(vals.max()), 3))
# ---- bore: D-shape from the half-level opening contours in the common fan frame
BC = np.load(f'{OUT}/bore_contours.npz'); bore = {}
flat_x, round_r, flat_az = [], [], []
for p in ('01', '02', '05'):
    c = BC[f'c{p}']; az = np.degrees(np.arctan2(c[:, 1], c[:, 0])); r = np.hypot(c[:, 0], c[:, 1])
    C = cams[p].centre(); azc = np.degrees(np.arctan2(C[1], C[0]))
    fl = c[(np.abs(c[:, 1]) < 1.6) & (c[:, 0] < 0)]                       # flat: chord near x = const < 0
    k, c0 = np.polyfit(fl[:, 1], fl[:, 0], 1)                             # x = k*y + c0
    nrm = np.array([-1.0, k]) / np.hypot(1, k)                            # outward normal of the flat (pointing to -x side)
    flat_x.append(abs(c0) / np.hypot(1, k)); flat_az.append(float(np.degrees(np.arctan2(nrm[1], nrm[0])) % 360))
    rd = r[(np.abs(az) < 100)]                                            # round part
    # exclude the far side as seen by that camera (lit far wall biases the contour): keep within +-100 deg of the camera azimuth
    rr = r[(np.abs((az - azc + 180) % 360 - 180) < 100) & (np.abs(az) < 105)]
    round_r.append(float(np.median(rr if len(rr) > 20 else rd)))
    bore[p] = dict(round_radius_units=round_r[-1], flat_distance_from_axis_units=float(flat_x[-1]), flat_normal_az_deg=flat_az[-1])
r_bore_c = float(np.mean(round_r)); d_flat = float(np.mean(flat_x)); az_flat = float(np.mean(flat_az))
# ---- strips cross-check
strip = {}
for p, pairs in (('02', SS.strips02()), ('05', SS.strips05())):
    pu = SS.pitch_units(cams[p], pairs, g['z_bot'] - 4 + 1.5)
    strip[p] = dict(pitches_model_units=[round(float(v), 3) for v in pu], mean_pitch_model_units=round(float(pu.mean()), 4),
                    mm_per_unit_if_pitch_as_laid_10mm=round(float(10 / pu.mean()), 4), mm_per_unit_if_strips_abut_kerf_0p5mm=round(float(9.5 / pu.mean()), 4),
                    mm_per_unit_if_strips_abut_kerf_1mm=round(float(9.0 / pu.mean()), 4),
                    hub_OD_mm_if_pitch_10mm=round(float(2 * g['R_out'] * 10 / pu.mean()), 2), hub_OD_mm_if_kerf_0p5mm=round(float(2 * g['R_out'] * 9.5 / pu.mean()), 2))
SIGS = {k: sig(k, k != 'draft_deg') for k in KEYS}
pickle.dump(dict(SIGS=SIGS, KEYS=KEYS, tags=tags, G_NOM=G_NOM, SIG_SCALE=SIG_SCALE, s_nom=s_nom, allmm=allmm, allscale=allscale, sig_formal=sig_formal, sig_f_formal=sig_f_formal, chi2red=chi2red, bore=bore, r_bore_c=r_bore_c, d_flat=d_flat, az_flat=az_flat, strip=strip), open(f'{OUT}/assemble_tmp.pkl', 'wb'))
print('s_nom %.4f chi2red %.2f' % (s_nom, chi2red)); print('formal sig (units)', {k: round(v, 3) for k, v in sig_formal.items()}); print('formal sig ln f', sig_f_formal)
print('bore', bore, r_bore_c, d_flat, az_flat); print('strips', strip)
for t in tags: print('%-14s s=%.4f ' % (t, allscale[t]) + ' '.join('%s=%.2f' % (k, allmm[t][k]) for k in KEYS))
for k in KEYS: print(k, round(nm[k], 3), sig(k, k != 'draft_deg'))

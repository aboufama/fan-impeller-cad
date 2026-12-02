"""Stage 4: image-space curves, normalisation, metrics, comparison 12 vs 13, JSON + overlays."""
import sys, os, json, time, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
from scipy.interpolate import UnivariateSpline
from scipy.ndimage import gaussian_filter
import p12_p13_final as F          # CFG (re-runs stage 3 on import: cheap, keeps things in sync)
import p12_p13_overlay as OV
WORK = '/home/user/fan-cad/work/'
r2 = lambda a: np.round(np.asarray(a, float), 2).tolist()

# ---------- reference numbers for strip 7, loaded fresh from the scene directories ----------
def strip_reference():
    ref = {}; mt = {}
    for sc in ['scene02', 'scene05']:
        for fn in ['strips.json', 'strips_outline_mm.json']:
            mt[f'{sc}/{fn}'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(WORK+f'{sc}/{fn}')))
    s2 = json.load(open(WORK+'scene02/strips.json')); m2 = json.load(open(WORK+'scene02/strips_outline_mm.json'))
    s5 = json.load(open(WORK+'scene05/strips.json')); m5 = json.load(open(WORK+'scene05/strips_outline_mm.json'))
    st2 = [x for x in s2['strips'] if x['label'] == 7][0]; st5 = [x for x in s5['strips'] if x['label'] == 7][0]
    ch = lambda a: float(np.linalg.norm(np.array(a[-1], float)-np.array(a[0], float)))
    arc = lambda a: float(np.sum(np.linalg.norm(np.diff(np.array(a, float), axis=0), axis=1)))
    root_ch = [ch(m2['per_focal_length'][k]['7_edge_root_side']) for k in m2['per_focal_length']] + [ch(m5['strips']['7']['edge_rootward_mm'])]
    tip_ch = [ch(m2['per_focal_length'][k]['7_edge_tip_side']) for k in m2['per_focal_length']] + [ch(m5['strips']['7']['edge_tipward_mm'])]
    root_arc = [arc(m2['per_focal_length'][k]['7_edge_root_side']) for k in m2['per_focal_length']] + [arc(m5['strips']['7']['edge_rootward_mm'])]
    def sagitta(root, tip):
        r_ = np.array(root, float); t_ = np.array(tip, float)
        if r_[0, 0] > r_[-1, 0]: r_ = r_[::-1]
        c_ = r_[-1]-r_[0]; L_ = np.linalg.norm(c_); ex_ = c_/L_; ey_ = np.array([-ex_[1], ex_[0]])
        x_ = (r_-r_[0])@ex_/L_; y_ = (r_-r_[0])@ey_
        if (t_.mean(0)-r_[0])@ey_ < 0: y_ = -y_
        A_ = np.stack([x_*(1-x_), x_*x_*(1-x_)], 1); co_ = np.linalg.lstsq(A_, y_, rcond=None)[0]
        return co_
    cos_ = [sagitta(m2['per_focal_length'][k]['7_edge_root_side'], m2['per_focal_length'][k]['7_edge_tip_side']) for k in m2['per_focal_length']]
    cos_ = [np.mean(cos_, axis=0), sagitta(m5['strips']['7']['edge_rootward_mm'], m5['strips']['7']['edge_tipward_mm'])]
    sag_co = np.mean(cos_, axis=0)
    c2 = st2['corners']; c5 = st5['corners']
    def end_offsets(tl, tr, rl, rr):
        tl, tr, rl, rr = map(lambda p: np.array(p, float), (tl, tr, rl, rr))
        ax = (tr-tl)/np.linalg.norm(tr-tl)
        return float((tl-rl)@ax), float((tr-rr)@ax), float(np.linalg.norm(tr-tl))
    o2 = end_offsets(c2['tip_side_left'], c2['tip_side_right'], c2['root_side_left'], c2['root_side_right'])
    o5 = end_offsets(c5['tip_left'], c5['tip_right'], c5['root_left'], c5['root_right'])
    ref = {
     'source_files_mtime': mt,
     'strip7_root_cut_chord_mm': round(float(np.mean(root_ch)), 1), 'strip7_root_cut_chord_mm_values': r2(root_ch),
     'strip7_root_cut_plan_arc_mm': round(float(np.mean(root_arc)), 1),
     'strip7_cut67_chord_mm': round(float(np.mean(tip_ch)), 1), 'strip7_cut67_chord_mm_values': r2(tip_ch),
     'chord_mm_sigma': 1.5,
     'strip7_width_mm_left_to_right': st5['width_centre_to_centre_mm']['stations'],
     'tip_side_edge_overhang_beyond_root_side_edge_frac_of_cut67': {
         'photo02': {'left_end': round(-o2[0]/o2[2], 3), 'right_end': round(o2[1]/o2[2], 3)},
         'photo05': {'left_end': round(-o5[0]/o5[2], 3), 'right_end': round(o5[1]/o5[2], 3)}},
     'root_cut_plan_sagitta_model': {'coeffs_a_b': r2(sag_co), 'formula': 'd_mm(xl) = xl*(1-xl)*(a + b*xl), xl = fraction of the root chord from the LEFT end; positive = root edge displaced toward the tip side (concave root cut)',
         'd_mm_at_xl_0.1_to_0.9': r2([xl*(1-xl)*(sag_co[0]+sag_co[1]*xl) for xl in np.arange(0.1, 0.95, 0.1)])},
     'label7_position_along_root_chord_from_left': 0.685,
     'ink_smudge_position_along_cut67_from_left': 0.344,
     'note': 'Strip 7 (root piece) in photos 02/05, labels upright: upper long edge = cut 6|7 (marker line, straight, ~42.8 mm), lower long edge = ragged root saw cut '
             '(concave in plan, chord ~37.2 mm, the strip is narrowest ~7.4 mm at 30-50 % from the left and widest ~10.5 mm at the right end). '
             'The piece is a trapezoid: the cut-6|7 edge overhangs the root-cut edge by ~2.5-3 mm at BOTH ends (measured along the cut-6|7 direction). '
             'Handwritten 7 sits mid-width at ~68 % of the root chord from the left; a black ink smudge touches the cut-6|7 edge at ~34 % from the left. '
             'mm values: bench-plane rectified outlines of scene02 (3 focal lengths) and scene05, loaded at run time.'}
    return ref

REF = strip_reference()

def offset_curve(P_, d):
    """offset polyline by d along its left-hand normal (-ty, tx) [image coords]"""
    t = np.gradient(P_, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    return P_ + d*n, n

def resample(P_, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    sv = np.arange(0, d[-1]+1e-9, step)
    return np.stack([np.interp(sv, d, P_[:, 0]), np.interp(sv, d, P_[:, 1])], 1), sv, d

def normalise(C):
    """C ordered free end -> fingers. returns xn (N,2), chord_px, R info"""
    p0, p1 = C[0], C[-1]; c = np.linalg.norm(p1-p0); ex = (p1-p0)/c
    ey = np.array([-ex[1], ex[0]])
    q = np.stack([(C-p0)@ex, (C-p0)@ey], 1)/c
    if abs(q[:, 1].max()) < abs(q[:, 1].min()): q[:, 1] *= -1; ey = -ey
    return q, c, ex, ey

OUTJ = {}
NORM = {}
for ph in ['12', '13']:
    cfg = F.CFG[ph]
    tr = dict(np.load(OUT+f'p{ph}_trace.npz'))
    d = np.load(OUT+f'p{ph}_straight1.npz'); S, off, s, xy, nrm = d['S'], d['off'], d['s'], d['xy'], d['n']
    im = cv2.imread(P+ph+'.png'); H, Wd = im.shape[:2]
    t = float(tr['t_px'])
    # U in image space, ordered fingers->free in sg; the burr side is +n of the straightening axis. Offset along U's own normal.
    Uim = tr['Uim']
    Cim, nU = offset_curve(Uim, t/2); Lim, _ = offset_curve(Uim, t)
    # make sure the offset went to the burr side
    burr_dir = np.stack([np.interp(tr['sg'], s, nrm[:, 0]), np.interp(tr['sg'], s, nrm[:, 1])], 1)
    if np.mean(np.sum(nU*burr_dir, 1)) < 0:
        Cim, _ = offset_curve(Uim, -t/2); Lim, _ = offset_curve(Uim, -t)
    # order free end -> fingers, 2 px spacing along the centre line; same stations for U and L
    Cf = Cim[::-1]; Uf = Uim[::-1]; Lf = Lim[::-1]; sgf = tr['sg'][::-1]
    Cr, sv, dd = resample(Cf, 2.0)
    Ur = np.stack([np.interp(sv, dd, Uf[:, 0]), np.interp(sv, dd, Uf[:, 1])], 1)
    Lr = np.stack([np.interp(sv, dd, Lf[:, 0]), np.interp(sv, dd, Lf[:, 1])], 1)
    sgr = np.interp(sv, dd, sgf)
    # silhouettes at the same stations (straightening-normal correspondence)
    Tst = np.interp(sgr, s, np.where(np.isfinite(tr['T']), tr['T'], np.nan)); Bst = np.interp(sgr, s, tr['Bs'])
    def to_img(sv_, ov):
        return np.stack([np.interp(sv_, s, xy[:, 0]) + ov*np.interp(sv_, s, nrm[:, 0]), np.interp(sv_, s, xy[:, 1]) + ov*np.interp(sv_, s, nrm[:, 1])], 1)
    Tr = to_img(sgr, Tst); Br = to_img(sgr, Bst)
    Ust = np.interp(sgr, tr['sg'], tr['U'])
    face_w = np.clip(Ust - Tst, 0, None)            # apparent width of the visible broad face
    sil_w = Bst - Tst                                # whole white silhouette (face + sawn face + burr)
    burr_excess = Bst - (Ust + t)
    e1 = np.load(OUT+f'p{ph}_edges1.npz'); il = int(e1['i_last'])
    tip = to_img(np.array([s[il]]), np.array([0.5*(tr['T'][il-4]+tr['Bs'][il-4]) if np.isfinite(tr['T'][il-4]) else 0.0]))[0]
    # ---- normalised shape
    q, chord, ex, ey = normalise(Cf)
    o = np.argsort(q[:, 0]); xs_, ys_ = q[o, 0], q[o, 1]
    xg = np.linspace(0, 1, 51); yg = np.interp(xg, xs_, ys_)
    spn = UnivariateSpline(xs_, ys_, k=4, s=len(xs_)*(0.0006**2))
    xf = np.linspace(0, 1, 1001); yf = spn(xf); d1 = spn.derivative(1)(xf); d2 = spn.derivative(2)(xf)
    imax = int(np.argmax(yf)); imin = int(np.argmin(yf))
    # curvature sign changes from a slightly smoother quintic fit (the ends 3 % are excluded: end effects of the fit)
    sp5 = UnivariateSpline(xf, yf, k=5, s=len(xf)*(0.0015**2)); c2 = sp5.derivative(2)(xf)
    core = (xf > 0.03) & (xf < 0.97)
    kk = np.where(core[1:] & (np.sign(c2[1:]) != np.sign(c2[:-1])))[0]
    infl = [round(float(xf[k+1]), 3) for k in kk]
    curv_peaks = {'min_curvature': round(float(c2[core].min()), 3), 'x_min_curvature': round(float(xf[core][np.argmin(c2[core])]), 3),
                  'max_curvature': round(float(c2[core].max()), 3), 'x_max_curvature': round(float(xf[core][np.argmax(c2[core])]), 3)}
    slope = lambda a, b: float(np.degrees(np.arctan(np.mean(d1[(xf >= a) & (xf <= b)]))))
    turn = slope(0.90, 0.97) - slope(0.03, 0.10)
    # turning angle of the image-space tangent between the two ends (camber angle)
    NORM[ph] = (xg, yg, xf, yf)
    # ---- edge blur from the top silhouette edge in the no-face zone
    Wm = gaussian_filter(whiteness(S), (2, 0))
    blur = []
    for sv_ in np.arange(30, 90, 4.0):
        i = int(sv_/0.25); p = Wm[i]; Ti = tr['T'][i]
        j = int(round((Ti-off[0])/0.25)); seg = p[j-24:j+25]; o_ = off[j-24:j+25]
        lo, hi = np.median(seg[:8]), np.median(seg[-8:])
        if hi-lo < 60: continue
        f = (seg-lo)/(hi-lo)
        try:
            x10 = np.interp(0.1, f, o_); x90 = np.interp(0.9, f, o_)
            if 0 < x90-x10 < 8: blur.append((x90-x10)/2.563)
        except Exception: pass
    blur_sigma = float(np.median(blur)) if blur else None
    # ---- scale / thickness in mm for both edge hypotheses
    hidden = 0.03
    def mm(chord_mm): 
        ppm = chord/(chord_mm*(1-hidden)); return ppm, t/ppm
    ppm_root, t_root = mm(REF['strip7_root_cut_chord_mm']); ppm_67, t_67 = mm(REF['strip7_cut67_chord_mm'])
    # obliquity about the chord axis from the visible face width (H1: strip width left->right = fingers->free)
    wst = np.array(REF['strip7_width_mm_left_to_right']); fr = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
    frac_from_fingers = 1 - sv/sv[-1]
    Wmm = np.interp(frac_from_fingers, fr, wst)
    alpha = np.degrees(np.arcsin(np.clip(face_w/(Wmm*ppm_root), 0, 1)))
    a_, b_ = REF['root_cut_plan_sagitta_model']['coeffs_a_b']
    xl = np.clip(frac_from_fingers, 0, 1)                       # H1: fingers = left end
    d_mm = xl*(1-xl)*(a_ + b_*xl)
    infl_px = d_mm*ppm_root*np.sin(np.radians(alpha))          # apparent shift toward the visible-face side (+y)
    qst, _, _, _ = normalise(Cr)
    y_corr = qst[:, 1] - infl_px/chord
    oo = np.argsort(qst[:, 0]); yg_corr = np.interp(xg, qst[oo, 0], y_corr[oo]); yg_corr[0] = 0.0; yg_corr[-1] = 0.0
    def at(fr_, sv=sv):
        k = int(np.argmin(np.abs(sv/sv[-1]-fr_))); return k
    NORMJ = {
     'definition': 'visible chord of the CENTRE LINE: free end of the sawn edge (0,0) -> last visible point at the fingers (1,0); +y = convex side of the dominant camber hump',
     'plus_y_is_image_side': 'right (the side of the visible glossy broad face)',
     'plus_y_dir_image_uv': r2(ey), 'chord_dir_image_uv': r2(ex),
     'chord_px': round(float(chord), 2), 'arc_px': round(float(dd[-1]), 2),
     'camber_norm': np.round(np.stack([xg, yg], 1), 4).tolist(),
     'max_camber': round(float(yf[imax]), 4), 'x_max_camber': round(float(xf[imax]), 3),
     'min_camber': round(float(yf[imin]), 4), 'x_min_camber': round(float(xf[imin]), 3),
     'end_slope_free_deg': round(slope(0.03, 0.10), 2), 'end_slope_fingers_deg': round(slope(0.90, 0.97), 2),
     'end_tangent_free_deg_raw_x0': round(float(np.degrees(np.arctan(d1[0]))), 2), 'end_tangent_fingers_deg_raw_x1': round(float(np.degrees(np.arctan(d1[-1]))), 2),
     'end_slope_free_deg_mean_x003_010': round(slope(0.03, 0.10), 2), 'end_slope_fingers_deg_mean_x090_097': round(slope(0.90, 0.97), 2),
     'mid_slope_deg': round(slope(0.45, 0.55), 2),
     'total_turning_deg': round(turn, 2), 'total_turning_deg_is': 'difference of the two mean end slopes (x 0.90-0.97 minus x 0.03-0.10); the raw end tangents at x=0 and x=1 are sensitive to the fit ends',
     'slope_convention': 'angle of the camber-line tangent to the visible chord, atan(dy/dx) in the normalised frame, x from the free end toward the fingers',
     'n_curvature_sign_changes': len(infl), 'inflection_x': infl,
     'curvature_norm_at_x': {str(x_): round(float(sp5.derivative(2)(x_)), 3) for x_ in [0.1, 0.2, 0.3, 0.5, 0.7, 0.9]},
     'curvature_extrema': curv_peaks,
     'shape_class': None,
     'thickness_over_visible_chord': round(t/chord, 4),
     'thickness_over_visible_chord_range': [round((t-1.5)/chord, 4), round((t+3.5)/chord, 4)],
    }
    OUTJ[ph] = dict(cfg=cfg, chord=chord, t=t, Cr=Cr, Ur=Ur, Lr=Lr, Tr=Tr, Br=Br, sv=sv, sgr=sgr, face_w=face_w, sil_w=sil_w, burr_excess=burr_excess,
                    alpha=alpha, blur_sigma=blur_sigma, tip=tip, infl_px=infl_px, yg_corr=yg_corr, xg=xg, norm=NORMJ, ppm_root=ppm_root, t_root=t_root, ppm_67=ppm_67, t_67=t_67, at=at, size=[Wd, H], tr=tr, hidden=hidden)
    # final curves for the overlay
    tr['Cim'] = Cim; tr['Lim'] = Lim
    np.savez(OUT+f'p{ph}_trace.npz.tmp.npz', **tr); os.replace(OUT+f'p{ph}_trace.npz.tmp.npz', OUT+f'p{ph}_trace.npz')
    OV.make(ph)
    print(ph, 'chord', round(chord, 1), 'arc', round(dd[-1], 1), 'max camber', NORMJ['max_camber'], '@', NORMJ['x_max_camber'], 'min', NORMJ['min_camber'], '@', NORMJ['x_min_camber'],
          'slopes', NORMJ['end_slope_free_deg_mean_x003_010'], NORMJ['mid_slope_deg'], NORMJ['end_slope_fingers_deg_mean_x090_097'], 'infl', infl, 't/c', NORMJ['thickness_over_visible_chord'],
          'blur', blur_sigma, 't_mm root/67', round(t_root, 2), round(t_67, 2), 'ppm', round(ppm_root, 2), round(ppm_67, 2))
    print('   face width px at 10..90% from free end:', np.round([face_w[at(f_)] for f_ in np.arange(0.0, 1.01, 0.1)], 1))
    print('   alpha deg                              :', np.round([alpha[at(f_)] for f_ in np.arange(0.0, 1.01, 0.1)], 1))

# ---------- comparison ----------
x12, y12, xf, yf12 = NORM['12']; x13, y13, _, yf13 = NORM['13']
dif = yf12 - yf13
cmp_ = {'rms_diff_norm': round(float(np.sqrt(np.mean(dif**2))), 4), 'max_abs_diff_norm': round(float(np.max(np.abs(dif))), 4), 'x_of_max_abs_diff': round(float(xf[np.argmax(np.abs(dif))]), 3),
        'mean_signed_diff_12_minus_13': round(float(np.mean(dif)), 4)}
print('comparison', cmp_)
np.savez(OUT+'p12_p13_report_tmp.npz', xf=xf, yf12=yf12, yf13=yf13)
import pickle
pickle.dump({'OUTJ': {k: {kk: vv for kk, vv in v.items() if kk not in ('at',)} for k, v in OUTJ.items()}, 'REF': REF, 'cmp': cmp_}, open(OUT+'p12_p13_report_tmp.pkl', 'wb'))

# =====================================================================================================
# JSON
# =====================================================================================================
def verify_status():
    st = {}
    for sc in ['scene01', 'scene02', 'scene05']:
        p = WORK+sc+'/verify_report.json'
        st[sc] = {'verify_report_present': os.path.exists(p), 'orig_backups': sorted([f for f in os.listdir(WORK+sc) if f.endswith('.orig')])}
    return st

VIEWQ = {'12': 0.5, '13': 0.6}
BENCH = {
 '12': 'six strips fanned like a hand of cards at image (705-905, 520-735), long axes running upper-left to lower-right, labels rotated ~90 deg; tip cap (thin pointed sliver with the rounded tip arc) on the right; whole loose blade touching the pile at its lower right; a blade tip of the fan at the upper-right image border',
 '13': 'identical pile to photo 12 (same six pieces, same mutual positions) at image (745-945, 575-790); whole loose blade at lower right (cut by the image border)',
}
for ph in ['12', '13']:
    o = OUTJ[ph]; other = '13' if ph == '12' else '12'
    cfg = o['cfg']; t = o['t']; chord = o['chord']; at = o['at']; N = len(o['Cr'])
    nj = dict(o['norm'])
    nj['shape_class'] = ('reflexed (S-type) camber line: one convex hump toward the visible (labelled) face over the free-end ~55 % of the chord (crown at x~0.31), '
                         'weak reverse curvature for x~0.55-0.86, convex again over the last ~15 % at the fingers; the line never crosses the chord')
    stations = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]
    fw = {f'{f_:.1f}': round(float(o['face_w'][at(f_)]), 1) for f_ in stations}
    al = {f'{f_:.1f}': round(float(o['alpha'][at(f_)]), 1) for f_ in stations}
    low_conf = [{'from_free_end_px': [round(float(o['sv'][-1]-18), 1), round(float(o['sv'][-1]), 1)], 'why': 'last ~18 px at the fingers: the finger skin may overlap the edge, the 3-4 px hook of the trace there may be partly occlusion'},
                {'from_free_end_px': [0.0, round(float((cfg['s_N']-cfg['s_cw1'])), 1)], 'why': 'free-end part where the broad face is wide: upper edge = crease between glossy cream face and rough sawn face, located to +-1.5 px (luminance profile anchors + yellowness threshold), not a silhouette'}]
    J = {
     'photo': ph+'.png', 'image_size_wh': o['size'],
     'strip': {
        'most_likely': 7, 'confidence': 0.85,
        'alternatives_not_excluded': [
            {'strip': 6, 'p': 0.08, 'why': 'only if the leftmost bench piece (label blob with a loop and a tail, read as 6) were strip 7'},
            {'strip': 'other', 'p': 0.07, 'why': 'bench labels are defocused; identification rests on piece count, piece shapes and blurred label shapes'}],
        'evidence': [
            '(a) bench: exactly 6 strip pieces + the whole loose blade; the rightmost piece is a thin pointed sliver bounded by the rounded tip arc = tip cap (strip 1), so the held strip is not strip 1; six label blobs, from left to right: loop+tail (6), squiggle (5), small closed loop (4, written with a closed top in photo 02), omega-like (3), zigzag (2), short dash (1): labels turned ~90 deg; approximate length ratios of the three left pieces read off a 5x crop (0.90, 0.93) match strips 6/5 and 5/4 (0.93, 0.95) better than 7/6 and 6/5 (0.81, 0.93)',
            '(b) held strip: far (tip-side) edge of the visible broad face overhangs the end of the near sawn edge by ~20 px (~8 % of the edge length) in BOTH photos, as the trapezoid shape of strip 7 predicts when its shorter root-cut edge is nearest the camera (cut-6|7 edge 7 % longer at each end); heavy saw burr; strong camber as expected at the root',
            '(c) on the glossy face, mid-width, ~30 % of the edge length from the free end, photo 12 shows a few faint grey strokes parallel to the edge where the handwritten 7 (68 % of the root chord from the left end, mid-width) would appear foreshortened if the free end is the right end; no legible label',
            '(d) photos 12 and 13 are the last two of the series, consistent with the photos being taken in strip order (root piece last)'],
        'bench': {'n_pieces': 6, 'labels_legible': [], 'labels_inferred_left_to_right': [6, 5, 4, 3, 2, 1], 'arrangement': BENCH[ph]}},
     'edge_facing_camera': {
        'value': 'root', 'confidence': 0.7,
        'meaning': 'the root-side long edge of strip 7 = the ragged saw cut where the blade was sawn off the hub (NOT one of the six marker-line cuts)',
        'alternative': {'value': 'tip', 'meaning': 'cut 6|7 seen from the tip side (then free end = left end)', 'p': 0.25},
        'note': ('Geometric linkage (chirality): the visible glossy face lies on the convex side of the camber and on the image right of the sawn face; if the labelled face is the convex one '
                 '(scene02 strips.json "lie": strips lie labelled face up as arches), only two holds are possible: [root cut toward camera + RIGHT end free] or [cut 6|7 toward camera + LEFT end free]. '
                 'Evidence for the first: (1) far edge overhangs the near edge by ~20 px at the free end in both photos although the visible face width differs 1.6x between them '
                 '(intrinsic trapezoid geometry of strip 7, expected ~18 px; the alternative needs a 27-35 deg tilt along the strip in both photos); '
                 '(2) the strongly curled end is free: photos 02/05 show the steep, bent-down end zone at the RIGHT ends of strips 4-7; '
                 '(3) faint strokes where the label 7 should be seen (photo 12), and NO black smudge on the visible face next to the near edge at ~34 % from the free end, where the alternative predicts the ink smudge of photos 02/05; '
                 '(4) the same apparent camber in both photos (rms 0.6 % chord) although the face visibility differs: visibility is a small rotation about the chord, not a large tilt along it; '
                 '(5) with the root-side edge shown for every strip (strip 1 necessarily shows its root-side cut 1|2) the seven photo groups give seven different sections. '
                 'Against: dark saw-mark dashes/specks on the sawn face near the free end look like marker ink; photo 01 however shows a dark smudge along the blade root on that side.')},
     'pinched_end': {'value': 'left', 'confidence': 0.7, 'free_end': 'right',
        'note': 'ends named as in photo 02 with labels upright. LINKED to edge_facing_camera: root cut <-> right end free, cut 6|7 <-> left end free (flip both together). The right end is the oblique end with the steep bent-down zone.'},
     'visible_broad_face': {'value': 'labelled', 'confidence': 0.8, 'image_side': 'right of the sawn face (glossy cream band widening toward the free end)',
        'note': 'the visible face is the CONVEX side of the camber (direct observation); that the convex side is the labelled/marker (+Z) face rests on the scene02 observation that the strips lie labelled face up as arches (ends dip), which I confirmed on 6x crops of strip 7 in photos 02/05 (bent-down right end zone). No legible label on the held strip; faint strokes in photo 12 only.'},
     'trace': {
        'order': 'free end -> fingers', 'spacing_px': 2.0, 'n_points': N,
        'centerline_px': r2(o['Cr']), 'upper_px': r2(o['Ur']), 'lower_px': r2(o['Lr']),
        'upper_is': ('image-right boundary of the sawn face = its corner with the convex (labelled) broad face. Fingers side (no face visible): sub-pixel half-level of the white silhouette edge; '
                     'thin-face zone: silhouette + linear face-width model; middle: end of the cream plateau in min(B,G,R) (half-level to the white sawn face); free-end part: crease from luminance-profile anchors '
                     'and b* (yellowness) threshold crossing; all merged by a robust cubic LSQ spline (knots every 30 px)'),
        'lower_is': f'INFERRED: upper boundary offset by a constant thickness of {t} px along the curve normal toward the burr side. The true back edge is buried in saw burr over most of the length; the thickness was read where the back edge is clean (see thickness_px_is)',
        'top_silhouette_px': r2(o['Tr']), 'top_silhouette_is': 'outer silhouette on the image-right side (far edge of the visible broad face where the face is visible; equals upper_px elsewhere); same stations as centerline_px',
        'burr_silhouette_px': r2(o['Br']), 'burr_silhouette_is': 'outer silhouette on the image-left side including saw burr (connected white region); same stations',
        'thickness_px': [t]*N,
        'thickness_px_is': ('constant; solid sawn-face thickness measured where the back edge is free of burr: photo 12 s=140-180 px from the fingers 7.2-8.0 px; photo 13 s=200-232 8.5-10 px and 8.8 px at s=170; '
                            'smooth bright band next to the fingers 7-8.5 px in both photos'),
        'thickness_px_range': [round(t-1.5, 1), round(t+3.5, 1)],
        'face_width_px': np.round(o['face_w'], 2).tolist(), 'silhouette_width_px': np.round(o['sil_w'], 2).tolist(),
        'centerline_sigma_px': {'random_fingers_half': 0.5, 'random_free_end_part': 1.5, 'systematic_across_from_thickness_assumption': 1.5},
        'upper_edge_fit_residual_px': 'rms of observations about the spline: silhouette 0.13-0.18, plateau-end crease 0.1-0.9, yellowness crease 0.8, profile anchors 0.4-0.8',
        'low_confidence_ranges': low_conf,
        'free_end_px': r2(o['Cr'][0]), 'last_fully_visible_point_px': r2(o['Cr'][-1]),
        'free_end_definition': 'end of the NEAR sawn edge (where the rough sawn face/burr stops and the clean oblique end edge of the strip begins), +-4 px along the strip; the glossy face continues ~20 px further (far corner of the strip)',
        'top_silhouette_at_free_end_station_px': r2(o['Tr'][0]), 'far_face_tip_px': r2(o['tip']),
        'far_face_tip_is': 'extreme point of the glossy face beyond the end of the near sawn edge (far corner region of the strip); not part of the section',
        'hidden_fraction_estimate': o['hidden'], 'hidden_fraction_range': [0.0, 0.10],
        'hidden_fraction_note': 'the strip is pinched on its broad faces behind the sawn edge; the edge is visible up to a small white end cap emerging between thumb and index finger, so almost nothing of the near edge is hidden (the end itself may sit 0-3 mm inside the skin fold). The trace stops ~4 px short of that cap (rounded end of the strip excluded); this is included in the estimate'},
     'perspective': {
        'view_quality': VIEWQ[ph],
        'broad_face_visible': True,
        'face_width_px_at_fraction_from_free_end': fw,
        'obliquity_deg_about_chord_axis_at_fraction_from_free_end': al,
        'obliquity_note': ('asin(face width / strip width), strip width 7.4-10.5 mm from photo 05 and the px/mm of this photo; assumes the far silhouette is the far long edge of the strip. '
                           'Zero over the fingers half, growing roughly linearly to the free end: a mixture of close-range perspective (the line of sight swings ~10 deg along the strip), a small rotation of the strip about its chord and blade twist across the strip width; these cannot be separated.'),
        'effect_on_apparent_camber': ('(1) rotation about the chord by alpha scales camber heights by cos(alpha) >= 0.95: negligible. (2) Because the near edge is the root cut, which is concave in plan by up to ~3 mm, points lying deeper appear shifted toward the visible-face side by depth*sin(alpha): '
                                      '<= ~1.5 px (0.6 % chord), inflating the hump slightly. (3) a tilt along the strip (not measurable, probably < 10 deg) shortens the chord by 1-cos: < 1.5 %. '
                                      '(4) the far edge is NOT traced: the upper boundary follows the crease, so the visible face does not bias the centre line except through crease errors (+-1.5 px).'),
        'depth_of_field': f'strip in focus (edge blur sigma {o["blur_sigma"]:.2f} px, saw marks resolved); bench and strips behind strongly defocused. The photo is low-resolution (stair-stepped edges of an upscaled frame are visible along the straight silhouette).',
        'edge_blur_sigma_px': round(o['blur_sigma'], 2)},
     'normalised': nj,
     'normalised_corrected_if_root_cut': {
        'camber_norm': np.round(np.stack([o['xg'], o['yg_corr']], 1), 4).tolist(),
        'max_camber': round(float(o['yg_corr'].max()), 4), 'x_max_camber': round(float(o['xg'][int(np.argmax(o['yg_corr']))]), 3),
        'predicted_inflation_px_at_fraction_from_free_end': {f'{f_:.1f}': round(float(o['infl_px'][at(f_)]), 2) for f_ in stations},
        'note': ('MODEL-BASED, valid only if the edge is the root cut held with the right end free: the root cut is concave in plan (sagitta up to ~3.4 mm, strip_reference.root_cut_plan_sagitta_model); '
                 'where the view is oblique by alpha about the chord, deeper points appear shifted toward the visible-face side by d*sin(alpha). That shift (<= ~1.7 px) was subtracted from the traced centre line. '
                 'Uncertainty of the correction ~50 %. The uncorrected curve in "normalised" is the direct measurement.')},
     'scale': {
        'assumed_edge': 'root cut of strip 7 (plan chord %.1f mm, photos 02/05)' % REF['strip7_root_cut_chord_mm'],
        'px_per_mm_estimate': round(o['ppm_root'], 2), 'px_per_mm_if_cut67': round(o['ppm_67'], 2),
        'blade_thickness_mm': round(o['t_root'], 2), 'blade_thickness_mm_sigma': 0.3, 'blade_thickness_mm_if_cut67': round(o['t_67'], 2),
        'blade_thickness_mm_range': [round((t-1.5)/o['ppm_root'], 2), round((t+3.5)/o['ppm_67'], 2)],
        'max_camber_mm': round(nj['max_camber']*chord/o['ppm_root'], 2), 'visible_chord_mm': round(chord/o['ppm_root'], 1),
        'note': f'px/mm = visible chord {chord:.1f} px / (edge chord x (1-hidden {o["hidden"]})). The chord of an arched strip lying on the bench is taken equal to its plan-view chord. Thickness = {t} px (+3.5/-1.5).',
        'handwriting_11mm_note': 'the solid sawn-face thickness of this root section is 1.25 +- 0.3 mm (1.0-1.8 mm over both edge hypotheses): a caliper reading of the blade thickness of 1.1 mm would explain the handwritten "1.1 mm" on the hub; 11 mm matches nothing measured here'},
     'strip_reference': REF,
     'overlay': f'p{ph}_overlay.png',
     'overlay_note': '5x crop, left clean, right annotated: red = upper_px, green = centerline_px, blue = lower_px (inferred), yellow dots = top silhouette, cyan dots = burr silhouette; numbers = arc position (px) from the fingers end of the straightening axis',
     'handedness_invariant': {
        'statement': ('In both possible holds the camber hump bulges toward the visible convex face (taken to be the labelled/+Z face). With the preferred reading (root cut, right end free): looking down on the labelled face with the labels upright as in photo 02, '
                      'the root section rises toward the viewer with its crown at ~31 % of the visible chord from the RIGHT end, falls steeply (about 19.5 deg to the chord) into the right end, and is nearly straight with a slight reverse curvature over the left half. '
                      'With the alternative reading (cut 6|7, left end free) left and right are exchanged and the section belongs to the 6|7 station.'),
        'crown_height_mm': round(nj['max_camber']*chord/o['ppm_root'], 2)},
     'flags': [
        'Photos 12 and 13 show the SAME strip (7, root piece), same edge, same grip; 13 is the better view (less of the broad face visible, uniform dark background).',
        'The edge shown is most likely the ROOT saw cut (p~0.7), i.e. the section at the hub junction, not a marker-line cut: it is not at a 10 mm station, the cut is ragged and concave in plan, and it lies ~7.4-10.5 mm (strip-7 width) inboard of cut 6|7. If instead it is cut 6|7 (p~0.25), the free end is the LEFT end and the trace is a second view of the section photographed with strip 6.',
        'Lower (back) boundary is inferred from a constant thickness; heavy saw burr hides it. Centre line = convex-side edge + half thickness; the convex-side edge is the measured quantity.',
        'Section is strongly cambered: crown 7.4-8.3 % of the visible chord at 31 % from the free end; S-type with a nearly straight finger half.',
        'The broad face is visible over the free-end ~55 % (photo 12 up to 20 px, photo 13 up to 13 px wide): the view is 10-17 deg oblique there; the crease, not the outer silhouette, was traced.',
        'Images are low-resolution upscaled frames: sub-pixel values are precise only to ~0.5 px.',
        'Briefing check: nothing contradicts it; photos 12/13 fit strip order (last strip = root piece).'],
     'verification_status_of_scene_dirs_at_write_time': verify_status(),
     'comparison_with_p'+other: {
        'same_strip': True,
        'same_strip_evidence': 'bench pile identical in both photos; same burr pattern along the edge (long burr fringe 20-130 px from the fingers, clean stretch, burr clump over the last 60 px), same dark saw marks ~55-65 px from the free end, same grip',
        'traces_agree': True,
        'rms_diff_norm': cmp_['rms_diff_norm'], 'max_abs_diff_norm': cmp_['max_abs_diff_norm'], 'x_of_max_abs_diff': cmp_['x_of_max_abs_diff'],
        'mean_signed_diff_12_minus_13': cmp_['mean_signed_diff_12_minus_13'],
        'rms_diff_px_at_this_photo_scale': round(cmp_['rms_diff_norm']*chord, 2),
        'max_camber': [OUTJ['12']['norm']['max_camber'], OUTJ['13']['norm']['max_camber']], 'max_camber_corrected_if_root_cut': [round(float(OUTJ['12']['yg_corr'].max()), 4), round(float(OUTJ['13']['yg_corr'].max()), 4)],
        'rms_diff_norm_corrected_if_root_cut': round(float(np.sqrt(np.mean((OUTJ['12']['yg_corr']-OUTJ['13']['yg_corr'])**2))), 4), 'x_max_camber': [OUTJ['12']['norm']['x_max_camber'], OUTJ['13']['norm']['x_max_camber']],
        'chord_px': [round(OUTJ['12']['chord'], 1), round(OUTJ['13']['chord'], 1)],
        'order': ['photo12', 'photo13'],
        'note': 'after normalisation the two centre lines differ by 0.6 % of the chord rms (~1.4 px); photo 12 gives a ~0.5 % chord higher hump (crease in the wide-face zone of photo 12 is the less certain one). Recommended: average them, weight 13 slightly higher.'},
    }
    save_json_atomic(OUT+f'p{ph}.json', J)
    print('wrote', OUT+f'p{ph}.json', os.path.getsize(OUT+f'p{ph}.json'))
# combined normalised mean curve for convenience
xg = NORM['12'][0]; ymean = 0.45*NORM['12'][1] + 0.55*NORM['13'][1]; ymean_c = 0.45*OUTJ['12']['yg_corr'] + 0.55*OUTJ['13']['yg_corr']
save_json_atomic(OUT+'p12_p13_mean_norm.json', {'definition': OUTJ['12']['norm']['definition'], 'weights': {'12': 0.45, '13': 0.55},
    'camber_norm_mean': np.round(np.stack([xg, ymean], 1), 4).tolist(), 'rms_diff_norm': cmp_['rms_diff_norm'],
    'camber_norm_mean_corrected_if_root_cut': np.round(np.stack([xg, ymean_c], 1), 4).tolist(), 'max_camber_mean': round(float(ymean.max()), 4), 'max_camber_mean_corrected_if_root_cut': round(float(ymean_c.max()), 4),
    'x_is': 'fraction of the visible chord from the free end (= right end of strip 7 as in photo 02 if the edge is the root cut)', 'plus_y_is': 'toward the convex / visible (labelled, +Z) face'})
for f in ['p12_p13_report_tmp.npz', 'p12_p13_report_tmp.pkl']:
    try: os.remove(OUT+f)
    except OSError: pass

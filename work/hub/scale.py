import numpy as np, json, pickle, sys
from fitlib import *
RULE = json.load(open(f'{W}/scene01/ruler.json'))
Hr = np.array(RULE['homography_rule_to_image']['matrix'])
T_RULE = 0.8   # assumed rule thickness (mm): graduated face above the bench
def rule_plane(f, size=PH['01']['size']):
    cx, cy = (size[0] - 1) / 2, (size[1] - 1) / 2
    Kinv = np.array([[1 / f, 0, -cx / f], [0, 1 / f, -cy / f], [0, 0, 1]])
    M = Kinv @ Hr
    lam = np.linalg.norm(M[:, 0]) / 25.4
    r1 = M[:, 0] / np.linalg.norm(M[:, 0]); wv = M[:, 1] / lam; T = M[:, 2] / lam
    if T[2] < 0: T, r1, wv = -T, -r1, -wv
    n = np.cross(r1, wv); n /= np.linalg.norm(n)
    if n.dot(T) > 0: n = -n
    h_rule = -n.dot(T)
    width = np.linalg.norm(wv); nonorth = 90 - np.degrees(np.arccos(np.clip(r1.dot(wv) / width, -1, 1)))
    return dict(n=n, h_bench=h_rule + T_RULE, T=T, r1=r1, width_mm=width, nonorth_deg=nonorth, lam=lam)
def f_orthogonal():
    from scipy.optimize import brentq
    return brentq(lambda f: rule_plane(f)['nonorth_deg'], 600, 3000)
def scale_from_rule(cam01, g, gap_mm):
    """mm per model unit such that the bottom-rim centre is gap_mm above the bench"""
    rp = rule_plane(cam01.f)
    Xc = cam01.t + cam01.R[:, 2] * g['z_bot']
    s = (gap_mm - rp['h_bench']) / rp['n'].dot(Xc)
    tilt = np.degrees(np.arccos(np.clip(cam01.R[:, 2].dot(rp['n']), -1, 1)))
    return s, tilt, rp
if __name__ == '__main__':
    print('f making the rule axes orthogonal: %.1f px' % f_orthogonal())
    for fn in sys.argv[1:]:
        sol = pickle.load(open(fn, 'rb')); g = sol['g']; cam = sol['cams']['01']
        out = []
        for gap in (0, 4, 8, 12):
            s, tilt, rp = scale_from_rule(cam, g, gap); out.append(s)
        print('%-22s f01=%.0f rule width %.2f mm nonorth %+.2f deg  hub-axis/bench-normal tilt %.2f deg | mm/unit at g=0,4,8,12: %s | OD(g=4)=%.2f' % (fn, cam.f, rp['width_mm'], rp['nonorth_deg'], tilt, np.round(out, 4), 2 * g['R_out'] * out[1]))

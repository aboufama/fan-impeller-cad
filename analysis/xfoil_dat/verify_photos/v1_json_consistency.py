"""Verifier: internal consistency of pNN.json (camber_norm vs pixel trace) and handedness of the normalised frame."""
import json, numpy as np
R = '/home/user/fan-impeller-cad/work/profiles/p%s.json'
for nn in ['03','04','06','07','08','09','10','11','12','13']:
    d = json.load(open(R % nn))
    n = d['normalised']; t = d['trace']
    c = np.array(n['chord_dir_image_uv'], float); p = np.array(n['plus_y_dir_image_uv'], float)
    # (u right, v down) -> (right, up)
    cr = np.array([c[0], -c[1]]); pr = np.array([p[0], -p[1]])
    hand = cr[0]*pr[1] - cr[1]*pr[0]
    C = np.array(t['centerline_px'], float)
    fe = C[0]; le = C[-1]
    L = np.linalg.norm(le - fe); e = (le - fe)/L
    nn_ = np.array([-e[1], e[0]])
    if nn_ @ p < 0: nn_ = -nn_
    xs = (C - fe) @ e / L; ys = (C - fe) @ nn_ / L
    cam = np.array(n['camber_norm'], float)
    yi = np.interp(cam[:,0], xs, ys)
    print(nn, 'strip', d['strip']['most_likely'], d['strip']['confidence'], '| hand(chord x plus_y, image right-up) %+.3f' % hand,
          '| chord_px trace %.1f json %.1f' % (L, n['chord_px']), '| camber_norm vs trace rms %.4f max %.4f' % (np.sqrt(np.mean((yi-cam[:,1])**2)), np.abs(yi-cam[:,1]).max()),
          '| e.dot(chord_dir) %.3f' % (e @ c), '| max %.4f@%.3f min %.4f@%.3f' % (cam[:,1].max(), cam[np.argmax(cam[:,1]),0], cam[:,1].min(), cam[np.argmin(cam[:,1]),0]),
          '| thick', d['scale'].get('blade_thickness_mm'), '| hidden', t.get('hidden_fraction_estimate'), '| n', len(cam))

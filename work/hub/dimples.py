import numpy as np, cv2, pickle
from fitlib import *
cv2.setNumThreads(1)
sol = pickle.load(open('sol_F_nominal.pkl', 'rb')); g = sol['g']; cams = sol['cams']; prep = sol['prep']
rows = []
for n in ('dimple_0', 'dimple_120', 'dimple_240'):
    X0 = np.array(prep[n]['X']); row = []
    for p in cams:
        xs = np.arange(-2.5, 2.5, 0.0125); Xg, Yg = np.meshgrid(xs, xs)
        P = np.stack([X0[0] + Xg.ravel(), X0[1] + Yg.ravel(), np.full(Xg.size, g['z_f'])], 1)
        uv = cams[p].proj(P).astype(np.float32)
        im = cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
        T = cv2.remap(im, uv[:, 0].reshape(Xg.shape), uv[:, 1].reshape(Xg.shape), cv2.INTER_CUBIC)
        T = cv2.normalize(T, None, 0, 255, cv2.NORM_MINMAX)
        for k in range(0, 400, 80): cv2.line(T, (k, 0), (k, 6), (0, 0, 255), 1)     # ticks every 1 unit
        cv2.putText(T, f'{n} {p}', (4, 392), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
        row.append(T)
    rows.append(np.hstack(row))
cv2.imwrite('dimples_rect.png', np.vstack(rows))

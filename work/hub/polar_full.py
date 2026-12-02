import numpy as np, cv2, sys
from fitlib import *
from polar import *
obs = load_obs(); P = Problem(obs); x = np.load(sys.argv[1] if len(sys.argv) > 1 else 'x_free.npy')
g, cams, rep = P.report(x)
PHI0 = {}
for p in cams:
    r, az = dimple_fan(cams[p], g, p); hr, ha = hand_az(cams[p], p)
    d = (az - ha + 180) % 360 - 180; PHI0[p] = az[np.argmin(np.abs(d))]
dr, dphi, rmax = 0.05, 0.25, 40
pols = {}
for p in cams:
    pols[p] = unwrap(p, cams[p], g, rmax=rmax, dr=dr, dphi=dphi, phi0=PHI0[p])
np.savez('polar_full.npz', **{f'pol_{p}': pols[p] for p in pols}, phi0=np.array([PHI0[p] for p in cams]))
for i in range(4):
    row = []
    for p in cams:
        c = pols[p][:, i * 360:(i + 1) * 360].copy()
        c = cv2.resize(c, None, fx=2, fy=1.5, interpolation=cv2.INTER_CUBIC)
        cv2.putText(c, f'{p} az {i*90}..{i*90+90}', (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
        for y in range(0, int(rmax / dr), 100): cv2.putText(c, f'r{y*dr:.0f}', (0, int(y * 1.5) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)
        row.append(c)
    cv2.imwrite(f'pf_{i}.png', np.hstack(row))
print(np.hstack(row).shape)

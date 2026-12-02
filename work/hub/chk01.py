import numpy as np, cv2, pickle
import overlay as ov
from fitlib import *
sol = pickle.load(open('sol_F_nominal.pkl', 'rb'))
z = np.load(f'{W}/scene01/hub_edges.npz')
def mk(names, cols):
    def extra(c, S, u0, v0):
        for n, col in zip(names, cols):
            for (u, v) in z[n]:
                q = (np.array([u, v]) - [u0, v0] + 0.5) * S - 0.5
                cv2.circle(c, (int(round(q[0])), int(round(q[1]))), 2, col, -1)
    return extra
ov.CROP['01'] = (415, 530, 545, 650)
c = ov.overlay('01', sol['cams']['01'], sol['g'], None, S=7, names=False, extra=mk(['boss_base', 'boss_top_edge'], [(0, 0, 0), (0, 90, 0)]))
cv2.imwrite('chk01_boss.png', c)
ov.CROP['01'] = (380, 495, 590, 690)
c = ov.overlay('01', sol['cams']['01'], sol['g'], None, S=5, names=False, extra=mk(['recess_floor_edge', 'recess_top_edge'], [(0, 0, 0), (120, 0, 120)]))
cv2.imwrite('chk01_step.png', c)

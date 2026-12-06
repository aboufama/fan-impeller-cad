import numpy as np, trimesh, math
from scipy.spatial import cKDTree
Z = np.load('v2_sections.npz')
m = trimesh.load('/home/user/fan-impeller-cad/deliverables/fan.stl')
T = m.triangles; C = T.mean(axis=1); tree = cKDTree(C)
def dist(P, k=40):
    _, idx = tree.query(P, k=k)
    tri = T[idx.ravel()]; pts = np.repeat(P, k, axis=0)
    cp = trimesh.triangles.closest_point(tri, pts)
    return np.linalg.norm(cp - pts, axis=1).reshape(len(P), k).min(axis=1)
def rz(deg):
    t = math.radians(deg); return np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
print('STL watertight', m.is_watertight)
for key in ['root', 'root@+0.5', '6|7', '5|6', '4|5', '3|4', '2|3', '1|2']:
    L = Z[key + '_loop']; idx = np.linspace(0, len(L) - 1, 1500).astype(int); P = L[idx]
    d = dist(P); d1 = dist(P @ rz(60).T); d2 = dist(P @ rz(-31.62).T)
    print('%-9s model loop -> fan.stl: max %.3f mm p95 %.3f mean %.4f | same loop on blade k=1 (+60 deg): max %.3f | without the azimuth: median %.2f mm'
          % (key, d.max(), np.percentile(d, 95), d.mean(), d1.max(), np.median(d2)))

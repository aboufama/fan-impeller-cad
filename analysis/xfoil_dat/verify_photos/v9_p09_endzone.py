"""Verifier: photo 09 end-zone sensitivity. Normalised camber of the primary trace and of alternative centre line A
(p09.json trace.alt_centerline_A_px, which differs only in the end zone), compared with 12/13 (same face per builder)."""
import json, numpy as np
ROOT = '/home/user/fan-impeller-cad'
def norm(C, plus):
    fe, le = C[0], C[-1]; L = np.linalg.norm(le - fe); e = (le - fe) / L; n = np.array([-e[1], e[0]])
    if n @ plus < 0: n = -n
    return (C - fe) @ e / L, (C - fe) @ n / L
g = np.linspace(0, 1, 201)
d = json.load(open(ROOT + '/work/profiles/p09.json'))
plus = np.array(d['normalised']['plus_y_dir_image_uv'])
C = np.array(d['trace']['centerline_px']); A = np.array(d['trace']['alt_centerline_A_px'])
print('primary n', len(C), 'alt A n', len(A), 'alt A first', A[0], 'primary first', C[0], 'last', C[-1], A[-1])
# alt A covers only the end zone? splice: use A where it exists, then primary
if len(A) < len(C):
    k = np.argmin(np.linalg.norm(C - A[-1], axis=1)); CA = np.vstack([A, C[k + 1:]])
else:
    CA = A
x0, y0 = norm(C, plus); xa, ya = norm(CA, plus)
cams = {'09': np.interp(g, x0, y0), '09altA': np.interp(g, xa, ya)}
for nn in ['10', '12', '13', '11', '08']:
    c = np.array(json.load(open(ROOT + '/work/profiles/p%s.json' % nn))['normalised']['camber_norm'])
    cams[nn] = np.interp(g, c[:, 0], c[:, 1])
for k in ['09', '09altA']:
    print(k, 'max %.4f@%.3f' % (cams[k].max(), g[np.argmax(cams[k])]), 'y(0.05) %.4f y(0.1) %.4f' % (np.interp(0.05, g, cams[k]), np.interp(0.1, g, cams[k])),
          ' rms vs: ' + ' '.join('%s %.2f%%' % (o, 100 * np.sqrt(np.mean((cams[k] - cams[o]) ** 2))) for o in ['10', '12', '13', '11', '08']))
print('12 vs 13 rms %.2f%%' % (100 * np.sqrt(np.mean((cams['12'] - cams['13']) ** 2))))
np.save(ROOT + '/analysis/xfoil_dat/verify_photos/p09_altA_camber.npy', np.column_stack([xa, ya]))

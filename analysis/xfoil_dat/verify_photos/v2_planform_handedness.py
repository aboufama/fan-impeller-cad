"""Verifier: is photo-02 'left' the LE?  Compare the strip planform (cut end points in photo 02) with the CAD outline
extents per cut line (pattern frame: -x = LE/ccw side, +x = TE/cw side)."""
import json, numpy as np
d = json.load(open('/home/user/fan-impeller-cad/work/scene02/strips.json'))
cad = json.load(open('/home/user/fan-impeller-cad/analysis/xfoil_dat/photo_cuts.json'))['cad_sections']
ends = {}
for s in d['strips']:
    k = s['label']; c = s['corners']
    if 'root_side_left' in c:
        name = 'root' if k == 7 else '%d|%d' % (k, k + 1)
        ends[name] = (np.array(c['root_side_left']), np.array(c['root_side_right']))
# frame: axis along the mean strip direction, origin at root-cut midpoint, y toward tip (image up)
ax = np.mean([s['axis_dir'] for s in d['strips']], axis=0); ax /= np.linalg.norm(ax)
up = np.array([ax[1], -ax[0]])            # perpendicular, pointing to image top (v decreasing)
if up[1] > 0: up = -up
o = 0.5 * (ends['root'][0] + ends['root'][1])
ppm = d['scale']['px_per_mm_from_mean_pitch']
print('cut   photo02 left_x  right_x  (mm, +x = image right)  |  CAD LE_x  TE_x')
for name in ['root', '6|7', '5|6', '4|5', '3|4', '2|3', '1|2']:
    L, R = ends[name]
    lx = (L - o) @ ax / ppm; rx = (R - o) @ ax / ppm; ly = (L - o) @ up / ppm
    print('%-5s %8.1f %8.1f  y %5.1f   |  %8.1f %8.1f' % (name, lx, rx, ly, cad[name]['x_range'][0], cad[name]['x_range'][1]))

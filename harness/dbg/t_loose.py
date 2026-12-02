import sys, math; sys.path.insert(0,'/home/user/fan-cad/harness')
import numpy as np, cv2, fanview as fv, synth, checks
from selftest import look_cam
hub, blade, feats = synth.synthetic_parts(0)
parts = fv.parts_from_arrays(hub, blade, feats, blade_cut_tris=blade)
fan = fv.build_fan(parts, 6, (0, 1)); size=(800,1124)
cam = look_cam(size, 1.0 * 1124, 63, 47, 330, -12, (-5, -60))
zb = float(fan.v[:, 2].min())
xy = checks._plane_points(cam, np.array([[540.0, 900.0]]), zb)[0, :2]
Rt, tt = checks.rest_pose(parts["blade_cut"], +1, math.radians(200), xy, zb)
bl = parts["blade_cut"].transformed(Rt, tt)
print('blade z range', bl.v[:,2].min()-zb, bl.v[:,2].max()-zb)
mask = fv.render_silhouette(bl, cam, size, supersample=3) > 127
print('mask area', mask.sum(), 'bbox', np.nonzero(mask.any(0))[0][[0,-1]], np.nonzero(mask.any(1))[0][[0,-1]])
rep = checks.loose_blade_check(parts, cam, mask, zb, n_refine=6)
for r in rep['starts']: print(r)
print('---- experiments')
tg = fv.MaskTarget(mask, None, None, 3, 3); bladeM=parts['blade_cut']; mpp=cam.mm_per_px()
def cam_of(R,t): return fv.Camera.from_Rt(cam.f, cam.cx, cam.cy, cam.R @ R, cam.R @ t + cam.tvec)
def height(c):
    R = cam.R.T @ c.R; t = cam.R.T @ (c.tvec - cam.tvec)
    return float((bladeM.v @ R[2] + t[2]).min() - zb)
for dpsi in (0, 5, 10, 20):
    R,t = checks.rest_pose(bladeM, +1, math.radians(200+dpsi), xy, zb)
    for nout in (4, 12):
        for pen in (0.5, 0.0):
            ce = cam_of(R,t)
            extra = (lambda cc: pen*height(cc)/mpp) if pen else None
            for s_, fsc in ((0.5,(8.0,5.0)),(1.0,(4.0,3.0))):
                ce = fv._icp(tg, bladeM, ce, s=s_, n_outer=nout, free_f=False, f_scales=fsc, extra=extra)
            cm = fv.compare(tg, bladeM, ce, 1.0)
            print(dpsi, nout, pen, 'iou %.4f cost %.3f h %.2f'%(cm['iou'], cm['cost'], height(ce)))

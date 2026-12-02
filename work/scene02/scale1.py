import numpy as np, json
from pose import *
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
pts=dict(C=R['pC'],D=R['pD'],E=R['pE'],F=R['pFn'])
far=np.vstack([O['far1'],O['far2']]); botp=np.vstack([O['bot'],O['rarc']])
ml,dl,_=O['line_left']; mr,dr,_=O['line_right']
for fr in (0.7,0.85,1.0,1.1,1.2,1.4,2.0):
    f=fr*H
    pose,circ,rms,sol=fit_pose(f,pts)
    ex,ey,n,t=pose
    tilt_axis_vs_optical=np.rad2deg(np.arccos(-n[2]))
    dh=t/np.linalg.norm(t); tilt_view=np.rad2deg(np.arccos(-(n@dh)))
    vp=np.array([f*n[0]/n[2]+CX0,f*n[1]/n[2]+CY0])
    # far silhouette & bottom rim
    rf,zf,rmsf=fit_circle_fixed_pose(f,pose,far,1.4,-0.03)
    rb,zb,rmsb=fit_circle_fixed_pose(f,pose,botp,1.4,-0.3)
    rb2,zb2,rmsb2=fit_circle_fixed_pose(f,pose,botp,1.4,-0.3,fix_r=rf)
    # distance of VP from measured tangent lines (px) and angular misfit
    def linedist(m,d,p): return float((p-m)@np.array([-d[1],d[0]]))
    def angmis(m,d):
        v=vp-m; v/=np.linalg.norm(v); dd=d if d@v>0 else -d
        return float(np.rad2deg(np.arcsin(np.clip(dd[0]*v[1]-dd[1]*v[0],-1,1))))
    print(f'f={fr:.2f}H tilt_view={tilt_view:.2f} tilt_opt={tilt_axis_vs_optical:.2f} tz={t[2]:.3f} VP=({vp[0]:.0f},{vp[1]:.0f}) rms',{k:round(v,3) for k,v in rms.items()})
    print('    circles (r,z in units of r_C):',{k:(round(v[0],4),round(v[1],4)) for k,v in circ.items()})
    print(f'    far: r={rf:.4f} z={zf:.4f} rms={rmsf:.3f} | bottom free: r={rb:.4f} z={zb:.4f} rms={rmsb:.3f} | bottom r=r_far: z={zb2:.4f} rms={rmsb2:.3f}')
    print(f'    tangent-line angular misfit vs axis VP: left {angmis(ml,dl):+.2f} deg, right {angmis(mr,dr):+.2f} deg')

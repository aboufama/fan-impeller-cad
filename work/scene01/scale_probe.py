import numpy as np
from scale_fit import *
for f in (800,900,1000,1123,1250):
    K,R,t,W,orth=bench_pose(f)
    r=fit(f,5.0,True); q=r['q']
    ax=np.array([q[11],q[12],1.0]); ax/=np.linalg.norm(ax)
    print(f"f={f}: W={W:.2f}mm orth={orth:.2f} | free-axis: OD={2*q[3]:.2f} hw={q[2]:.2f} tilt={np.degrees(np.arccos(ax[2])):.2f} deg, axis xy=({q[11]:.3f},{q[12]:.3f}) rms={r['rms_all']:.3f}")
    r2=fit(f,5.0,False); q2=r2['q']
    print(f"       fixed axis: OD={2*q2[3]:.2f} hw={q2[2]:.2f} rms={r2['rms_all']:.3f}")
    # camera-frame axis direction and angle to ray through hub centre
    axc=R@ax; ctr=np.array([q[0],q[1],0])+ax*(-T_RULE+5+q[2])/ax[2]; cc=R@ctr+t
    print('       axis in camera frame',axc.round(4),' angle axis vs ray to hub centre: %.2f deg'%np.degrees(np.arccos(abs(axc@cc)/np.linalg.norm(cc))),' bench normal in cam',(R@[0,0,1]).round(4),' dist cam-hub %.1f mm'%np.linalg.norm(cc))

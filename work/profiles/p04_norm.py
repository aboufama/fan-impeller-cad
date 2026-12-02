import numpy as np
from p03_p04_lib import *
t=np.load(O+'p04_trace.npz')
for nm,low in (('const-thickness',t['lower']),('measured white edge',t['lower_meas']),('mean',0.5*(t['lower']+t['lower_meas']))):
    cen=0.5*(t['upper']+low)[::-1]   # free end first
    r=normalise(cen)
    print(nm,'chord %.1f px arc %.1f  max camber %.4f at x=%.3f  min %.4f at x=%.3f  flip %g'%(r['chord_px'],r['arc_len_px'],r['max_camber'],r['x_max_camber'],r['min_camber'],r['x_min_camber'],r['flip']))
    print('   end slopes deg: free %.2f  finger %.2f'%(np.degrees(np.arctan(r['d1'][8])),np.degrees(np.arctan(r['d1'][-9]))))
    print('   y at x=0.1..0.9:',np.round(np.interp(np.arange(0.1,0.95,0.1),r['xx'],r['yy']),4))
    k=r['kappa']; sg=np.sign(k[20:-20]); ch=np.nonzero(np.diff(sg)!=0)[0]
    print('   curvature sign changes at x=',np.round(r['xx'][20:-20][ch],3),' kappa(x=0.1,0.3,0.5,0.7,0.9)=',np.round(np.interp([0.1,0.3,0.5,0.7,0.9],r['xx'],k),3))

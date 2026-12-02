import sys; sys.path.insert(0,'.')
import fit as F, numpy as np, fitlib as fl
from fitlib import fm
st=F.load(sys.argv[1]); p=st['params']; d=p['design']
for k in ['theta_deg','z','pitch_deg','yaw_deg']: print(k, np.round(d[k],2))
print('c0', np.round([c[0] for c in d['camber']],4)); print('c1', np.round([c[1] for c in d['camber']],4))
ab=np.array(p['meta']['marker_lines_ab']).reshape(-1,2); print('marker a', np.round(ab[:,0],2), 'spacing', np.round(np.diff(ab[:,0]),2), 'b', np.round(ab[:,1],3))
v=st['views'][0]; kk=[k for k,i in v.screen_of_model.items() if i==3][0]
mr=F.marker_residuals(p, v.cam, kk); print('marker rms px per line', [round(float(np.sqrt((r**2).mean())),2) for r in mr])
for y in (11,21,31,41,51,61):
    sc=fm.section_curve(p, float(y)); print(y,'chord',round(sc['chord_mm'],1),'max camber',round(sc['max_camber'],4),'pitch',round(sc['pitch_deg'],1))
print('lowest', round(fm.lowest_point(p)['z'],2), 'tip radius', round(fm.axial_extent(p)['tip_radius'],2))
for v in st['views']: print(v.sid, 'f/H', round(v.cam.f/v.sc.H,3), 'pp-centre', round(v.cam.cx-(v.sc.W-1)/2,1), round(v.cam.cy-(v.sc.H-1)/2,1))

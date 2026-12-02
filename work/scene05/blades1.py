import numpy as np, json, cv2
from lib import *
C=np.load('cont_fan_final.npy'); n=len(C)
hub_c=np.array([499.53,468.47])     # recess floor-edge ellipse centre (top-face features); see hub.json
# junction corners (concave corners of the contour, from the corner detector) -- contour runs clockwise on screen
J={'b0_ccw':2720,'b0_cw':225,'b1_ccw':301,'b1_cw_wedge_apex':977,'b1_corner':897,'b4_ccw':1411,'b4_cw':2023,'b5_ccw':2093,'b5_cw':2660}
segs={0:(2720,225),1:(301,897),4:(1411,2023),5:(2093,2660)}
out={}
for b,(i0,i1) in segs.items():
    idx=np.arange(i0,i1+1) if i1>=i0 else np.r_[np.arange(i0,n),np.arange(0,i1+1)]
    P=C[idx]; r=np.hypot(*(P-hub_c).T); k=int(np.argmax(r))
    tip=P[k]; ang=np.rad2deg(np.arctan2(tip[1]-hub_c[1],tip[0]-hub_c[0]))
    # radial frame through the root midpoint
    A,B=P[0],P[-1]; mid=0.5*(A+B); er=(mid-hub_c)/np.linalg.norm(mid-hub_c); et=np.array([-er[1],er[0]])   # et = clockwise on screen (u right, v down): rotate er by +90deg
    x=(P-mid)@et; y=(P-mid)@er
    stations=[]
    for yy in np.arange(20,200,20):
        m=np.abs(y-yy)<1.5
        if m.sum()>=2: stations.append((int(yy),round(float(x[m].min()),1),round(float(x[m].max()),1)))
    out[b]=dict(tip=tip.round(2).tolist(),tip_idx=int(idx[k]),r_tip=float(r[k]),tip_angle=float(ang),root_chord=float(np.linalg.norm(B-A)),
                x_ccw_cw_at_radial_stations=stations,ymax=float(y.max()),x_at_tip=float(x[k]))
    print('blade',b,'tip',tip.round(1),'idx',idx[k],'r',r[k].round(1),'ang',ang.round(1),'root chord',np.linalg.norm(B-A).round(1),'ymax',y.max().round(1),'x_tip',x[k].round(1))
    print('    y: (xmin,xmax) ',stations)
# loose blade: root down, tip up ; frame: radial = from root-chord midpoint toward tip
Lc=np.load('cont_loose_ref.npy')
print('loose n',len(Lc),'bbox',Lc.min(0).round(1),Lc.max(0).round(1))
np.save('blades_tmp.npy',out,allow_pickle=True)

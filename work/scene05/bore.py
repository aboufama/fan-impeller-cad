import numpy as np, cv2
from hub2 import *
from skimage import measure
np.set_printoptions(linewidth=250,precision=2,suppress=True)
u0,v0,u1,v1=476,440,518,484
sub=cv2.GaussianBlur(L,(0,0),0.6)[v0:v1,u0:u1]
print('min L',sub.min(),'plateau',np.median(sub))
lev=0.5*(sub.min()+np.median(sub))
cs=measure.find_contours(sub,lev)
c=max(cs,key=len); P=np.c_[c[:,1]+u0,c[:,0]+v0]
print('level',lev,'n',len(P))
np.save('bore_contour.npy',P)
e_bt=np.load('tmp_boss_top.npy')
q=e_bt[3]/e_bt[2]; th=e_bt[4]
# iterative: fit shape-constrained ellipse, reject points more than 0.7 px inside (the flat)
m=np.ones(len(P),bool)
e=np.array([497,461,11,11*q,th])
for it in range(6):
    e,d,t=fit_geom(P[m],e,(q,th))
    d,t=ell_dist(e,P)
    m=d>-0.7
print('constrained round-part fit',to_json(e),'n',m.sum(),'rms',np.sqrt(np.mean(d[m]**2)).round(3))
ef,df,tf=fit_geom(P[m]); print('free fit round part',to_json(ef),'rms',np.sqrt(np.mean(df**2)).round(3))
flat=P[~m]; d_flat=d[~m]
print('flat pts',len(flat),'max depth inside ellipse',(-d_flat).max().round(2))
# line fit to the central 70% of the flat points
k=np.argsort(flat[:,0]); fl=flat[k][int(0.15*len(flat)):int(0.85*len(flat))]
vx,vy,x0,y0=cv2.fitLine(fl.astype(np.float32),cv2.DIST_L2,0,0.01,0.01).ravel()
print('flat line through',x0,y0,'dir',vx,vy,'angle deg',np.rad2deg(np.arctan2(vy,vx)))
n=np.array([-vy,vx]); dist_c=abs((np.array([x0,y0])-e[:2])@n)
print('distance of flat line from round-part centre',dist_c.round(2),'px; ratio to a',(dist_c/e[2]).round(3))
np.save('tmp_bore.npy',e); np.save('bore_round_pts.npy',P[m]); np.save('bore_flat_pts.npy',flat)
print('interior mean BGR',im[456:466,490:503].reshape(-1,3).mean(0).round(0),' lower-right bright patch BGR',im[466:470,498:506].reshape(-1,3).mean(0).round(0))
show('h_bore.png',[P[m],flat],[e],box=(476,440,518,484),s=24,lo=20,hi=250)

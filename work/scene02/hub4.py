import cv2, numpy as np, json
from scipy.optimize import least_squares
from lib import *
from hub3 import fit_con, TH, RHO, ring_con
from hub2 import view
c=np.load('cont_fan_final.npy'); n=len(c)
R=np.load('tmp_rings.npy',allow_pickle=True).item()
C,D,E=R['C'],R['D'],R['E']
far1=c[2131:2184]; far2=c[170:235]
far=np.vstack([far1,far2])
e_un,rms_un=fit_ellipse(far)
print('far unconstrained',{k:round(v,2) for k,v in e_un.items()},'rms',round(rms_un,3))
e_far,pfar=fit_con(far,dict(cx=395,cy=352,a=128))
print('far constrained',{k:(round(float(v),2)) for k,v in e_far.items()})
# side lines
left=c[1592:1650]; right=c[745:870]
def fit_line(p):
    m=p.mean(0); u,s,vt=np.linalg.svd(p-m); d=vt[0]; r=(p-m)@vt[1]
    return m,d,float(np.sqrt(np.mean(r**2))),r
for nm,p in (('left',left),('right',right)):
    m,d,rms,r=fit_line(p); print(nm,'line through',m.round(2),'dir',d.round(4),'angle',round(np.rad2deg(np.arctan2(d[1],d[0])),2),'rms',round(rms,3),'n',len(p),'max|r|',round(np.abs(r).max(),2))
bot=c[1003:1056]
print('bottom pts',bot[0].round(1),bot[-1].round(1))
np.save('tmp_outline.npy',dict(far1=far1,far2=far2,left=left,right=right,bot=bot,e_far=e_far,e_far_un=e_un),allow_pickle=True)
view('far',260,235,540,300,5,[e_far,e_un],[far])

import cv2, numpy as np
from lib import *
from hub3 import ring_con, fit_con, TH, RHO
from hub1 import ring_points, L
from hub2 import view
im=load()
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
# scan: mean signed radial gradient vs ellipse scale for far and near sectors, to find soft rings
Ls=cv2.GaussianBlur(L,(0,0),1.5)
C=R['C']
for nm,sect,cen in (('far',(200,320),(396.0,358.0)),('near',(40,140),(396.0,358.0)),('left',(150,200),(396,358)),('right',(330,30),(396,358))):
    rows=[]
    for a in np.arange(92,130,1.0):
        e=dict(cx=cen[0],cy=cen[1],a=a,b=a*RHO,theta_deg=TH)
        t=np.linspace(0,2*np.pi,720,endpoint=False)
        p=ell_pts(e,t)
        ang=np.rad2deg(np.arctan2(p[:,1]-cen[1],p[:,0]-cen[0]))%360
        k=((ang>=sect[0])&(ang<=sect[1])) if sect[0]<sect[1] else ((ang>=sect[0])|(ang<=sect[1]))
        rows.append((a,bilinear(Ls,p[k]).mean()))
    rows=np.array(rows)
    g=np.gradient(rows[:,1])
    print(nm,' '.join(f'{int(a)}:{v:.0f}({d:+.1f})' for (a,v),d in zip(rows[::2],g[::2])))

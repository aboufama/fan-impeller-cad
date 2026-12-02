import json, numpy as np, cv2
from verify_lib import *
im=photo()
hub=json.load(open(D+'hub.json'))
c0=np.array([395.5,357.0]); th=np.deg2rad(-18.527); rho=0.89379
ang=np.arange(0,360,0.5); rad=np.arange(0,140,0.25)
A,R=np.meshgrid(np.deg2rad(ang),rad)
# param angle t measured in ellipse frame; point = c0 + R*(cos t * e1 + rho*sin t * e2)
e1=np.array([np.cos(th),np.sin(th)]); e2=np.array([-np.sin(th),np.cos(th)])
P=c0[None,None,:]+R[...,None]*(np.cos(A)[...,None]*e1+rho*np.sin(A)[...,None]*e2)
pol=sample(im.astype(np.float32),P,order=1).clip(0,255).astype(np.uint8)
g=cv2.cvtColor(pol,cv2.COLOR_BGR2GRAY)
cl=cv2.createCLAHE(clipLimit=4.0,tileGridSize=(4,8)).apply(g)
out=cv2.cvtColor(cl,cv2.COLOR_GRAY2BGR)
out=cv2.resize(out,None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR)   # 1440 x 1120
ov=out.copy()
cols=[(0,0,255),(0,128,255),(0,255,255),(0,255,0),(255,255,0),(255,0,0),(255,0,255),(128,0,255)]
k=0
for f in hub['features']:
    if f['cx'] is None: continue
    p=ell_pts(f,1440)
    d=p-c0; x=d@e1; y=(d@e2)/rho
    t=(np.degrees(np.arctan2(y,x)))%360; r=np.hypot(x,y)
    for ti,ri in zip(t,r):
        px=int(round(ti/0.5*2)); py=int(round(ri/0.25*2))
        if 0<=px<ov.shape[1] and 0<=py<ov.shape[0]: ov[py,px]=cols[k%8]
    cv2.putText(ov,f['name'],(10+170*k,ov.shape[0]-8),cv2.FONT_HERSHEY_SIMPLEX,0.45,cols[k%8],1,cv2.LINE_AA)
    k+=1
for canvas in (out,ov):
    for a in range(0,360,30):
        cv2.putText(canvas,str(a),(a*4+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1,cv2.LINE_AA); cv2.line(canvas,(a*4,0),(a*4,6),(0,255,255),1)
    for r in range(0,140,10):
        cv2.putText(canvas,str(r),(2,r*8+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1,cv2.LINE_AA)
cv2.imwrite(D+'verify_tiles/polar_raw.png',out); cv2.imwrite(D+'verify_tiles/polar_ov.png',ov)

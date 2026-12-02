import cv2, numpy as np, sys
from lib import *
im,L,C=load()
cx,cy=float(sys.argv[1]),float(sys.argv[2]); rmax=float(sys.argv[3]); out=sys.argv[4]
nth=1440; rs=4
th=np.arange(nth)/nth*2*np.pi
r=np.arange(0,rmax,1/rs)
U=cx+np.outer(r,np.cos(th)); V=cy+np.outer(r,np.sin(th))
Pl=cubic(cv2.GaussianBlur(L,(0,0),0.6),U,V)
np.save(out+'.npy',Pl.astype(np.float32))
g=np.clip((Pl-40)/(95-40),0,1)
g8=(g*255).astype(np.uint8)
cl=cv2.createCLAHE(clipLimit=4.0,tileGridSize=(4,8)).apply(g8)
vis=cv2.cvtColor(cl,cv2.COLOR_GRAY2BGR)
for d in range(0,360,30):
    x=int(d/360*nth); cv2.line(vis,(x,0),(x,12),(0,255,255),1); cv2.putText(vis,str(d),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
for rr in range(0,int(rmax),10):
    y=int(rr*rs); cv2.line(vis,(0,y),(8 if rr%50 else 20,y),(0,255,255),1)
    if rr%50==0: cv2.putText(vis,str(rr),(22,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
cv2.imwrite(out+'.png',vis)
cv2.imwrite(out+'_a.png',vis[:, :nth//2]); cv2.imwrite(out+'_b.png',vis[:, nth//2:])
print(vis.shape)

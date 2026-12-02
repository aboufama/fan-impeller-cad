import cv2, numpy as np, sys
from lib import *
im,L,C=load()
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=int(sys.argv[5]); out=sys.argv[6]
lo=float(sys.argv[7]) if len(sys.argv)>7 else 60; hi=float(sys.argv[8]) if len(sys.argv)>8 else 96
g=np.clip((L-lo)/(hi-lo),0,1)
g8=(g*255).astype(np.uint8)[v0:v1,u0:u1]
g8=cv2.resize(g8,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4)).apply(g8)
vis=cv2.cvtColor(cl,cv2.COLOR_GRAY2BGR)
for u in range((u0//10+1)*10,u1,10):
    x=int((u-u0+0.5)*s); cv2.line(vis,(x,0),(x,vis.shape[0]),(0,255,255) if u%50==0 else (0,120,120),1 if u%50 else 1, cv2.LINE_4) if u%50==0 else cv2.line(vis,(x,0),(x,8),(0,255,255),1)
    if u%50==0: cv2.putText(vis,str(u),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,255),1)
for v in range((v0//10+1)*10,v1,10):
    y=int((v-v0+0.5)*s)
    if v%50==0:
        cv2.line(vis,(0,y),(vis.shape[1],y),(0,255,255),1); cv2.putText(vis,str(v),(4,y-4),cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,255,255),1)
    else: cv2.line(vis,(0,y),(8,y),(0,255,255),1)
cv2.imwrite(out,vis); print(vis.shape)

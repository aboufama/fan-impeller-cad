import cv2, sys, numpy as np
# usage: enhcrop.py u0 v0 u1 v1 scale out [lo hi]  -> contrast-stretched colour crop
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5]); out=sys.argv[6]
im=cv2.imread('/home/user/fan-cad/photos/05.png').astype(np.float32)
c=im[v0:v1,u0:u1]
if len(sys.argv)>8:
    lo,hi=float(sys.argv[7]),float(sys.argv[8])
else:
    lo,hi=np.percentile(c,1),np.percentile(c,99)
c=np.clip((c-lo)/(hi-lo),0,1)*255
c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
# grid ticks every 10 px
for u in range((u0//10+1)*10,u1,10):
    x=int((u-u0)*s); cv2.line(c,(x,0),(x,6 if u%50 else 14),(0,255,255),1)
    if u%50==0: cv2.putText(c,str(u),(x+2,24),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
for v in range((v0//10+1)*10,v1,10):
    y=int((v-v0)*s); cv2.line(c,(0,y),(6 if v%50 else 14,y),(0,255,255),1)
    if v%50==0: cv2.putText(c,str(v),(16,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
cv2.imwrite(out,c); print(c.shape, lo, hi)

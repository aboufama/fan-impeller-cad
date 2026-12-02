import sys, cv2, numpy as np
cv2.setNumThreads(1)
# usage: crop.py u0 v0 u1 v1 scale out [gamma]
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5]); out=sys.argv[6]
img=cv2.imread('/home/user/fan-cad/photos/05.png')
c=img[v0:v1,u0:u1]
if len(sys.argv)>7:
    g=float(sys.argv[7])
    c=(255*(c/255.0)**g).clip(0,255).astype(np.uint8)
c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
# ticks
H,W=c.shape[:2]
for u in range((u0//10+1)*10,u1,10):
    x=int((u-u0+0.5)*s); L=8 if u%50==0 else 4
    cv2.line(c,(x,0),(x,L),(0,0,255),1)
    if u%50==0: cv2.putText(c,str(u),(x+2,18),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
for v in range((v0//10+1)*10,v1,10):
    y=int((v-v0+0.5)*s); L=8 if v%50==0 else 4
    cv2.line(c,(0,y),(L,y),(0,0,255),1)
    if v%50==0: cv2.putText(c,str(v),(10,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
cv2.imwrite(out,c)
print(c.shape)

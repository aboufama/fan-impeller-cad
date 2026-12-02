import sys
from lib import *
img,lab=load()
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5]); out=sys.argv[6]
clip=float(sys.argv[7]) if len(sys.argv)>7 else 3.0
tile=int(sys.argv[8]) if len(sys.argv)>8 else 4
# stretch L in white range only
L=lab[...,0]
c=L[v0:v1,u0:u1]
m=mask_fan()[v0:v1,u0:u1]
lo,hi=np.percentile(c[m],[1,99.5]) if m.sum()>50 else (c.min(),c.max())
g=((c-lo)/(hi-lo)).clip(0,1)
g=(255*g).astype(np.uint8)
cl=cv2.createCLAHE(clipLimit=clip,tileGridSize=(tile,tile))
g=cl.apply(g)
g=cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
c=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
ticks(c,u0,v0,u1,v1,s)
cv2.imwrite(out,c); print(c.shape,lo,hi)

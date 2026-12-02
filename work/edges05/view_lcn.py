import sys
from lib import *
img,lab=load()
u0,v0,u1,v1=map(int,sys.argv[1:5]); s=float(sys.argv[5]); out=sys.argv[6]
sg=float(sys.argv[7]) if len(sys.argv)>7 else 5.0
rng=float(sys.argv[8]) if len(sys.argv)>8 else 6.0
L=lab[...,0]
m=cv2.GaussianBlur(L,(0,0),sg)
d=L-m
c=d[v0:v1,u0:u1]
g=(127.5+127.5*c/rng).clip(0,255).astype(np.uint8)
g=cv2.resize(g,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
c=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
ticks(c,u0,v0,u1,v1,s)
cv2.imwrite(out,c); print(c.shape)

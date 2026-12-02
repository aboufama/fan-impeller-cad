import cv2, sys
# usage: crop.py u0 v0 u1 v1 scale out [src]
u0,v0,u1,v1=[int(x) for x in sys.argv[1:5]]; s=float(sys.argv[5]); out=sys.argv[6]
src=sys.argv[7] if len(sys.argv)>7 else '/home/user/fan-cad/photos/01.png'
im=cv2.imread(src)
c=im[v0:v1,u0:u1]
c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
cv2.imwrite(out,c)
print(c.shape)

import cv2,sys
cv2.setNumThreads(1)
# usage: crop.py photo u0 v0 u1 v1 scale out
p,u0,v0,u1,v1,s,out=sys.argv[1],*map(int,sys.argv[2:6]),float(sys.argv[6]),sys.argv[7]
im=cv2.imread(f'/home/user/fan-cad/photos/{p}.png')
c=im[v0:v1,u0:u1]
c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_LANCZOS4)
cv2.imwrite(out,c)
print(c.shape)

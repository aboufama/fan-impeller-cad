import cv2, numpy as np, sys
# enhcrop.py u0 v0 u1 v1 S gain sigma out
u0,v0,u1,v1=[int(x) for x in sys.argv[1:5]]; S=int(sys.argv[5]); gain=float(sys.argv[6]); sig=float(sys.argv[7]); out=sys.argv[8]
im=cv2.imread('/home/user/fan-cad/photos/01.png')
g=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
hp=g-cv2.GaussianBlur(g,(0,0),sig)
c=hp[v0:v1,u0:u1]
cb=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
cv2.imwrite(out,np.clip(128+cb*gain,0,255).astype(np.uint8))

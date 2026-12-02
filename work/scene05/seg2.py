import cv2, numpy as np, sys
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/05.png')
L=np.load('feat_L.npy'); C=np.load('feat_C.npy')
Cs=cv2.GaussianBlur(C,(0,0),1.0)
thr=float(sys.argv[1]) if len(sys.argv)>1 else 65
m=((Cs<16)&(L>thr)).astype(np.uint8)
lab,n=ndi.label(m)
sizes=ndi.sum(m,lab,range(1,n+1))
keep=np.argsort(sizes)[::-1][:3]
out=np.zeros_like(m)
for k in keep: out[lab==k+1]=1
# fan = component containing (480,450)
fan=(lab==lab[450,440]).astype(np.uint8)
fan=ndi.binary_fill_holes(fan).astype(np.uint8)
cv2.imwrite('dbg_m1.png',fan*255)
ov=im.copy()
cnts,_=cv2.findContours(fan,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ov,cnts,-1,(0,0,255),1)
cv2.imwrite('dbg_ov1.png',ov)

import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
bs=cv2.GaussianBlur(b,(0,0),1.0)
m=(bs<14)&(L>168)
lab_,n=ndi.label(m)
seed=lab_[600,470]
print('seed',seed)
m1=lab_==seed
m1=ndi.binary_fill_holes(m1)
cv2.imwrite('mask0.png',(m1*255).astype(np.uint8))
ov=im.copy()
cnts,_=cv2.findContours(m1.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ov,cnts,-1,(0,0,255),1)
cv2.imwrite('dbg_ov0.png',ov)
print(m1.sum(), [len(c) for c in cnts])
ys,xs=np.nonzero(m1); print(xs.min(),xs.max(),ys.min(),ys.max())

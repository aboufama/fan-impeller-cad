import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
f=np.load('f.npy')
fs=cv2.GaussianBlur(f,(0,0),0.7)
m=fs>160
lab_,n=ndi.label(m)
m1=lab_==lab_[600,470]
m1=ndi.binary_fill_holes(m1)
ink=(L<170)&(np.hypot(a,b)<14)
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))
closed=cv2.morphologyEx(m1.astype(np.uint8),cv2.MORPH_CLOSE,k)>0
# restrict ink closing to the marked blade region (bbox)
reg=np.zeros_like(m1); reg[735:960,350:580]=True
m2=m1|(closed&ink&reg)
m2=ndi.binary_fill_holes(m2)
# small opening to remove 1px whiskers
cv2.imwrite('mask1.png',(m2*255).astype(np.uint8))
ov=im.copy()
cnts,_=cv2.findContours(m2.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ov,cnts,-1,(0,0,255),1)
cv2.imwrite('dbg_ov1.png',ov)
print(m2.sum(), [len(c) for c in cnts])

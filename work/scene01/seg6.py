import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
f=np.load('f.npy')
fs=cv2.GaussianBlur(f,(0,0),0.7)
bs=cv2.GaussianBlur(b,(0,0),1.0)
as_=cv2.GaussianBlur(a,(0,0),1.0)
shade=(fs>112)&(bs<13.0)&(as_<3.0)
# clutter zones: only core allowed
zone=np.zeros(f.shape,bool)
zone[300:620,0:300]=True; zone[300:480,300:375]=True
zone[400:760,745:]=True       # steel bar
zoneB=np.zeros(f.shape,bool); zoneB[380:560,0:230]=True
core=np.where(zoneB,fs>190,np.where(zone,fs>166,fs>160))
lab_,n=ndi.label(core)
core=lab_==lab_[600,470]
cand=core|(shade&~zone)
lab2,n=ndi.label(cand)
m=lab2==lab2[600,470]
m=ndi.binary_fill_holes(m)
ink=(L<170)&(np.hypot(a,b)<14)
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))
closed=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,k)>0
reg=np.zeros_like(m); reg[735:960,350:580]=True
m2=m|(closed&ink&reg)
m2=ndi.binary_fill_holes(m2)
# remove thin whiskers: opening with 3x3 then keep the main component
k3=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))
m3=cv2.morphologyEx(m2.astype(np.uint8),cv2.MORPH_OPEN,k3)>0
lab3,n=ndi.label(m3); m3=lab3==lab3[600,470]
cv2.imwrite('mask2.png',(m3*255).astype(np.uint8))
ov=im.copy()
cnts,_=cv2.findContours(m3.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ov,cnts,-1,(0,0,255),1)
cv2.imwrite('dbg_ov2.png',ov)
print(m3.sum(), [len(c) for c in cnts])

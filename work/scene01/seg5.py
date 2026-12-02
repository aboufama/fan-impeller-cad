import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
f=np.load('f.npy')
fs=cv2.GaussianBlur(f,(0,0),0.7)
for thr in (120,):
    m=fs>thr
    lab_,n=ndi.label(m)
    m1=lab_==lab_[600,470]
    m1=ndi.binary_fill_holes(m1)
    ov=im.copy()
    cnts,_=cv2.findContours(m1.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(ov,cnts,-1,(0,0,255),1)
    cv2.imwrite(f'dbg_ov_thr{thr}.png',ov)
    print(thr,m1.sum())

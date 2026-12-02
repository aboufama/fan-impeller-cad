import cv2, numpy as np, json
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
mask=cv2.imread('mask_fan.png',0)>0
reg=np.zeros_like(mask); reg[745:955,350:575]=True
ink=(L<140)&(np.hypot(a,b)<16)&mask&reg
ink2=cv2.morphologyEx(ink.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,7),np.uint8))>0
lab_,n=ndi.label(ink2)
objs=ndi.find_objects(lab_)
comps=[]
for i,sl in enumerate(objs):
    area=(lab_[sl]==i+1).sum(); w=sl[1].stop-sl[1].start; h=sl[0].stop-sl[0].start
    if w>40: comps.append((i+1,area,sl[1].start,sl[1].stop,sl[0].start,sl[0].stop))
for c in comps: print(c)
vis=np.zeros(mask.shape+(3,),np.uint8); vis[ink2]=(255,255,255)
cv2.imwrite('dbg_ink.png',cv2.resize(vis[740:960,345:580],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))
np.save('ink_labels.npy',lab_)

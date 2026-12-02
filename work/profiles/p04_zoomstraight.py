import cv2, numpy as np
from p03_p04_lib import *
im,L,C,a,b=load('04')
d=np.load(O+'p04_straight2.npz'); s=d['s']; c=d['c']; n=d['n']
def view(sa,sb,fn,z=10):
    ss=np.arange(sa,sb,1.0/z)
    ci=np.c_[np.interp(ss,s,c[:,0]),np.interp(ss,s,c[:,1])]
    ni=np.c_[np.interp(ss,s,n[:,0]),np.interp(ss,s,n[:,1])]; ni/=np.linalg.norm(ni,axis=1)[:,None]
    chs=[straighten(im[...,i].astype(np.float32),ci,ni,half=18,dn=1.0/z)[0] for i in range(3)]
    rgb=np.transpose(np.dstack(chs).clip(0,255).astype(np.uint8),(1,0,2)).copy()
    for o in (-7.8,7.2,10.2):
        y=int((o+18)*z)
        for x in range(0,rgb.shape[1],12): rgb[y,x:x+3]=(0,0,255) if o<0 else ((255,0,0) if o<8 else (0,160,0))
    for sv in range(int(np.ceil(sa/10)*10),int(sb),10):
        cv2.putText(rgb,str(sv),(int((sv-sa)*z),14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,0),1)
    cv2.imwrite(O+fn,rgb); print(fn,rgb.shape)
view(10,130,'p04_zs_a.png'); view(120,240,'p04_zs_b.png'); view(230,350,'p04_zs_c.png')

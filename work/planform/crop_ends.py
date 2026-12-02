import cv2, numpy as np
from data import *
from strips_geom import strip_sides
for ph,(x0,y0,x1,y1),k in [('02',(250,828,340,1000),7),('05',(380,1000,480,1185),6)]:
    I=img(ph); raw=crop_up(I,x0,y0,x1,y1,k); can=raw.copy()
    S,_=strip_sides(ph)
    for s,d in S.items(): draw_poly(can,d['contour'],x0,y0,k,(0,0,255),True,1)
    # contrast-stretched version
    lab=cv2.cvtColor(raw,cv2.COLOR_BGR2LAB); L=lab[...,0]; cl=cv2.createCLAHE(3.0,(4,4)).apply(L); lab[...,0]=cl; enh=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    cv2.imwrite(f'dbg_ends_{ph}.png',np.hstack([raw,can,enh]))

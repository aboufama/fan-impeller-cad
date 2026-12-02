"""Reference measurements of the strips in photos 02 and 05 (plan view on the bench): zoomed crops with a pixel grid for landmark reading."""
import cv2, numpy as np
from p03_p04_lib import *
def grid_crop(name, roi, z, out, step=20):
    im=cv2.imread(P+name+'.png'); x0,y0,x1,y1=roi
    cr=cv2.resize(im[y0:y1,x0:x1],None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    for x in range((x0//step+1)*step,x1,step):
        X=int((x-x0)*z+(z-1)/2); cv2.line(cr,(X,0),(X,cr.shape[0]),(255,160,0) if x%100 else (0,0,255),1)
        cv2.putText(cr,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int((y-y0)*z+(z-1)/2); cv2.line(cr,(0,Y),(cr.shape[1],Y),(255,160,0) if y%100 else (0,0,255),1)
        cv2.putText(cr,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    cv2.imwrite(O+out,cr); print(out,cr.shape)
grid_crop('05',(230,930,480,1060),6,'p03_ref05_strip1_grid.png')
grid_crop('02',(120,760,340,880),6,'p03_ref02_strip1_grid.png')

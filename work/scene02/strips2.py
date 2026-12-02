import cv2, numpy as np
from scipy import ndimage as ndi
from lib import *
from mask2 import refine_contour, L, C
from mask3 import raster
x0,y0,x1,y1=95,760,332,1035
u=((L>66)&(C<13.5))|((C<9.5)&(L>20))
u[:y0]=0; u[y1:]=0; u[:,:x0]=0; u[:,x1:]=0
u=ndi.binary_closing(u,np.ones((3,3)))
lb,n=ndi.label(u); sz=ndi.sum(u,lb,range(1,n+1))
u=ndi.binary_fill_holes(lb==np.argmax(sz)+1)
u=ndi.binary_opening(u,np.ones((2,2)))
lb,n=ndi.label(u); sz=ndi.sum(u,lb,range(1,n+1)); u=lb==np.argmax(sz)+1
cv2.imwrite('m_strips_union_raw.png',u.astype(np.uint8)*255)
c,c2,dn,disp=refine_contour(u,rng=2.0)
np.save('cont_strips_ref.npy',c2); np.save('cont_strips_init.npy',c)
print(len(c2),np.percentile(disp,[1,25,50,75,99]),(dn<6).sum())
from zoomc import zoom
zoom('stripsA',95,762,335,902,5,[c,c2],cols=[(255,128,0),(0,0,255)])
zoom('stripsB',95,890,335,1035,5,[c,c2],cols=[(255,128,0),(0,0,255)])

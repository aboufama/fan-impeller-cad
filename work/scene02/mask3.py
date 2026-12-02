import cv2, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from lib import *
from mask2 import refine_contour, lab, L, C, labs
H,W=L.shape
def raster(poly,ss=8):
    big=np.zeros((H*ss,W*ss),np.uint8)
    q=np.round(((np.asarray(poly)+0.5)*ss-0.5)*16).astype(np.int32).reshape(-1,1,2)
    cv2.fillPoly(big,[q],255,cv2.LINE_8,shift=4)
    small=cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)
    return small>=128
strict=(C<13.5)&(L>66)
loose=(C<13.5)&(L>45)
poly=np.array([(289,424),(298,443),(304,456),(310,467),(314,473),(330,492),(345,509),(390,509),(395,515),(420,530),(505,470),(530,440),(548,362),(545,300),(505,300),(300,424)],np.int32)
pm=np.zeros(L.shape,np.uint8); cv2.fillPoly(pm,[poly],1)
m=strict|(loose&(pm>0))
lb,n=ndi.label(m)
fan=ndi.binary_fill_holes(lb==lb[400,392])
c,c2,dn,disp=refine_contour(fan)
# second pass from the refined polygon
fan2=raster(c2)
fan2=ndi.binary_fill_holes(fan2)
lb,n=ndi.label(fan2); fan2=lb==lb[400,392]
np.save('cont_fan_ref.npy',c2)
cv2.imwrite('m3_fan.png',fan2.astype(np.uint8)*255)
print(len(c2), fan2.sum())

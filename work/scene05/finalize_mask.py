import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
im,L,C=load()
H,W=L.shape
P=np.load('cont_fan_ref.npy')
def poly2mask(P,ss=4):
    # supersampled polygon fill; pixel (u,v) covers [u-0.5,u+0.5]; mask = coverage>=0.5
    big=np.zeros((H*ss,W*ss),np.uint8)
    Q=np.round((P+0.5)*ss-0.5).astype(np.int32)
    cv2.fillPoly(big,[Q.reshape(-1,1,2)],255)
    cov=cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)
    return cov>=128
m=poly2mask(P)
# thin sliver hanging from the low end of the cut stub: too thin/ragged for the +-3 px normal search.
# Hand-traced polygon (from the 20x view z_sliver.png and the L table; +-1 px), unioned with the refined polygon.
SLIVER=np.array([(543.5,631.5),(540,633),(536,636),(533,639.5),(531.5,643),(530,646.5),(529.3,649.6),(531.5,649.2),(533.2,646.2),(536,643.6),(540,641.8),(544,641),(548,640.8),(549.6,638),(549.2,634.5),(550,632)],float)
np.save('sliver_poly.npy',SLIVER)
m2=m|poly2mask(SLIVER)
m2=ndi.binary_fill_holes(m2)
cv2.imwrite('mask_fan.png',m2.astype(np.uint8)*255)
# final contour: refined contour everywhere except in the sliver box, where the pixel contour (smoothed) is used
c=mask_outer_contour(m2)
c=resample_closed(c,0.5)
# snap contour points back onto the refined polyline where they are within 0.8 px of it (i.e. everywhere except the sliver)
from scipy.spatial import cKDTree
Pd=resample_closed(P,0.1)
tr=cKDTree(Pd)
d,i=tr.query(c)
insl=(c[:,0]>525)&(c[:,0]<552)&(c[:,1]>629)&(c[:,1]<653)&(d>0.8)
c2=np.where(insl[:,None],c,Pd[i])
# remove duplicates / reorder: keep monotone progress
keep=np.r_[True,np.hypot(*np.diff(c2,axis=0).T)>1e-6]
c2=c2[keep]
c2=resample_closed(c2,1.0)
# orientation: make it run clockwise on screen (positive shoelace area in u-right/v-down coords)
if signed_area(c2)<0: c2=c2[::-1]
np.save('cont_fan_final.npy',c2)
print('mask px',m2.sum(),'contour pts',len(c2),'area',signed_area(c2))

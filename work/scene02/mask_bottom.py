import cv2, numpy as np
from scipy import ndimage as ndi
from lib import *
from mask2 import refine_contour, lab, L, C, labs
from mask3 import raster
strict=(C<13.5)&(L>60)
lb,n=ndi.label(strict)
loose=ndi.binary_fill_holes(lb==lb[900,430])
c,c2,dn,disp=refine_contour(loose)
np.save('cont_loose_ref.npy',c2); np.save('cont_loose_contrast.npy',dn)
print('loose',len(c2),np.percentile(disp,[1,25,50,75,99]),(dn<6).sum())
# strips union (for outer boundary): close the dark ink gaps
st=(C<14.5)&(L>25)
st[:740]=0; st[:,330:]=0
# remove loose blade
lb,n=ndi.label(st)
ids=np.unique(lb[780:1020,110:320]); 
sz=ndi.sum(st,lb,range(1,n+1))
big=np.argmax(sz)+1
su=ndi.binary_fill_holes(ndi.binary_closing(lb==big,np.ones((3,3))))
cv2.imwrite('m_strips_union_raw.png',su.astype(np.uint8)*255)
c,c2,dn,disp=refine_contour(su)
np.save('cont_strips_ref.npy',c2)
print('strips',len(c2),np.percentile(disp,[1,25,50,75,99]),(dn<6).sum())

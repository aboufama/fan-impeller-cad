import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/05.png')
L=np.load('feat_L.npy'); C=np.load('feat_C.npy')
# smooth chroma slightly (jpeg chroma is blocky)
Cs=cv2.GaussianBlur(C,(0,0),1.0)
m=((Cs<15)&(L>50))
m=m.astype(np.uint8)
lab,n=ndi.label(m)
sizes=ndi.sum(m,lab,range(1,n+1))
order=np.argsort(sizes)[::-1]
for i in order[:8]:
    ys,xs=np.where(lab==i+1)
    print(i+1,int(sizes[i]),xs.min(),xs.max(),ys.min(),ys.max())
cv2.imwrite('dbg_m0.png',m*255)
ov=im.copy()
cnts,_=cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
cv2.drawContours(ov,cnts,-1,(0,0,255),1)
cv2.imwrite('dbg_ov0.png',ov)

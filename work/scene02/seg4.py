import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/02.png')
L=np.load('feat_L.npy'); C=np.load('feat_C.npy')
s=np.minimum((14-C)/4,(L-45)/10)
np.save('feat_s.npy',s)
m=s>0
lab,n=ndi.label(m)
sz=ndi.sum(m,lab,range(1,n+1))
order=np.argsort(sz)[::-1]
for i in order[:6]:
    ys,xs=np.where(lab==i+1); print(i+1,sz[i],xs.min(),xs.max(),ys.min(),ys.max())
out=np.zeros_like(im)
cols=[(255,255,255),(0,255,0),(0,0,255),(255,0,0),(0,255,255)]
for k,i in enumerate(order[:5]):
    out[lab==i+1]=cols[k]
cv2.imwrite('dbg_m1.png',out)

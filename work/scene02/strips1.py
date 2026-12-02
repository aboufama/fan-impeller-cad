import cv2, numpy as np
from scipy import ndimage as ndi
from lib import *
im=load()
L=np.load('feat_L.npy'); C=np.load('feat_C.npy')
x0,y0,x1,y1=95,760,335,1035
white=(L>66)&(C<13.5)
white[:y0]=0; white[y1:]=0; white[:,:x0]=0; white[:,x1:]=0
lb,n=ndi.label(white)
sz=ndi.sum(white,lb,range(1,n+1))
print(n,sorted(sz)[::-1][:12])
out=im.copy()
rng=np.random.RandomState(1)
cols=rng.randint(60,255,(n+1,3))
for i in np.argsort(sz)[::-1][:12]:
    out[lb==i+1]=cols[i+1]
    ys,xs=np.where(lb==i+1); print(i+1,int(sz[i]),int(xs.mean()),int(ys.mean()))
cv2.imwrite('dbg_strips_white.png',cv2.resize(out[y0:y1,x0:x1],None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST))

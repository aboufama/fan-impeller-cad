import cv2, numpy as np
from lib import *
from zoomc import zoom
im=load()
L=np.load('feat_L.npy')
x0,y0,x1,y1=255,225,545,525
g=np.clip((L-55)/(96-55),0,1)
g=(g**1.6*255).astype(np.uint8)
cl=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(4,4))
e=np.zeros_like(g); e[y0:y1,x0:x1]=cl.apply(g[y0:y1,x0:x1])
e3=cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
zoom('hub_enh',x0,y0,x1,y1,4,[],img=e3,out='z_hub_enh.png',grid=10)
zoom('hub_raw',x0,y0,x1,y1,4,[],out='z_hub_raw.png',grid=10)
# gradient magnitude view
Ls=cv2.GaussianBlur(L,(0,0),1.0)
gx=cv2.Sobel(Ls,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(Ls,cv2.CV_32F,0,1,ksize=3)/8
gm=np.hypot(gx,gy)
gv=np.clip(gm*40,0,255).astype(np.uint8)
zoom('hub_grad',x0,y0,x1,y1,4,[],img=cv2.cvtColor(gv,cv2.COLOR_GRAY2BGR),out='z_hub_grad.png',grid=10)

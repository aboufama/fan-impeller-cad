import cv2, numpy as np
from skimage import restoration
P='/home/user/fan-cad/photos/'
im=cv2.imread(P+'09.png')
x0,y0,x1,y1=490,630,760,900
c=im[y0:y1,x0:x1].astype(np.float64)/255.
out=[]
for r in [3,4.5,6]:
    k=int(2*np.ceil(r)+3)
    yy,xx=np.mgrid[:k,:k]-k//2
    psf=((xx**2+yy**2)<=r*r).astype(float); psf=cv2.GaussianBlur(psf,(0,0),0.7); psf/=psf.sum()
    d=np.stack([restoration.richardson_lucy(c[...,i],psf,num_iter=25) for i in range(3)],-1)
    d=np.clip(d,0,1)
    d=cv2.resize((d*255).astype(np.uint8),None,fx=4,fy=4,interpolation=cv2.INTER_LANCZOS4)
    cv2.putText(d,f'RL disc r={r}',(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.9,(0,0,255),2)
    out.append(d)
cv2.imwrite('p09_bench_deconv.png',np.hstack(out))
# also gray stretched version
g=cv2.cvtColor(im[y0:y1,x0:x1],cv2.COLOR_BGR2GRAY).astype(float)
g=cv2.resize(g,None,fx=5,fy=5,interpolation=cv2.INTER_CUBIC)
g=np.clip((g-150)/(235-150),0,1)
cv2.imwrite('p09_bench_stretch.png',(g*255).astype(np.uint8))

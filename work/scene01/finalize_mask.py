import cv2, numpy as np, json
from scipy import ndimage as ndi
from skimage import draw
im=cv2.imread('/home/user/fan-cad/photos/01.png'); H,W=im.shape[:2]
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
c=np.load('contour_refined.npy')
N=len(c)
ink=(L<150)&(np.hypot(a,b)<14)
reg=np.zeros_like(ink); reg[735:960,350:590]=True
ink&=reg
inkd=ndi.binary_dilation(ink,iterations=1)
near=ndi.map_coordinates(inkd.astype(np.float32),[c[:,1],c[:,0]],order=0)>0
# extend flags by 2 samples
flag=ndi.binary_dilation(near,iterations=2)
# wrap-safe: assume flagged runs do not cross index 0
lab_,n=ndi.label(flag)
c2=c.copy(); runs=[]
for k in range(1,n+1):
    idx=np.nonzero(lab_==k)[0]
    i0,i1=idx[0]-1,idx[-1]+1
    if i0<0 or i1>=N: continue
    if len(idx)>22: print('skip long run',len(idx),c[idx].mean(0).round(1)); continue
    t=(idx-i0)/(i1-i0)
    chord=c[i0][None]*(1-t[:,None])+c[i1][None]*t[:,None]
    e=c[i1]-c[i0]; w=c[idx]-c[i0]; dev=np.abs(e[0]*w[:,1]-e[1]*w[:,0]).max()/np.linalg.norm(e)
    if dev>3.2: print('skip corner run',len(idx),c[idx].mean(0).round(1),dev); continue
    runs.append((int(i0),int(i1),float(dev),c[idx].mean(0).round(1).tolist()))
    c2[idx]=chord
for pa,pb in [((371.6,863.3),(367.0,876.0))]:
    i0=int(np.argmin(np.hypot(*(c-pa).T))); i1=int(np.argmin(np.hypot(*(c-pb).T)))
    if i0>i1: i0,i1=i1,i0
    idx=np.arange(i0+1,i1); t=(idx-i0)/(i1-i0)
    e=c[i1]-c[i0]; w=c[idx]-c[i0]; dev=np.abs(e[0]*w[:,1]-e[1]*w[:,0]).max()/np.linalg.norm(e)
    c2[idx]=c[i0][None]*(1-t[:,None])+c[i1][None]*t[:,None]
    runs.append((i0,i1,float(dev),c[idx].mean(0).round(1).tolist()))
print('ink runs (i0,i1,maxdev_px,centre):'); [print(r) for r in runs]
# resample to 1 px
def resample(c,step=1.0):
    cc=np.vstack([c,c[:1]]); d=np.hypot(*np.diff(cc,axis=0).T); s=np.concatenate([[0],np.cumsum(d)])
    n=int(round(s[-1]/step)); t=np.linspace(0,s[-1],n,endpoint=False)
    return np.c_[np.interp(t,s,cc[:,0]),np.interp(t,s,cc[:,1])]
c2=resample(c2,1.0)
# make orientation clockwise on screen (u right, v down): signed area positive in image coords
area=0.5*np.sum(c2[:,0]*np.roll(c2[:,1],-1)-np.roll(c2[:,0],-1)*c2[:,1])
print('signed area (image coords, >0 = clockwise on screen):',area)
if area<0: c2=c2[::-1]
np.save('contour_final_tmp.npy',c2)
mask=draw.polygon2mask((H,W),c2[:,::-1])
cv2.imwrite('mask_fan.png',(mask*255).astype(np.uint8))
np.save('ink_runs.npy',np.array([r[3] for r in runs]))
print(len(c2),mask.sum())

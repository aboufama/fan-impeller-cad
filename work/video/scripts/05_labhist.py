import cv2, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
FR='/home/user/fan-cad/video/frames/f%04d.png'
ids=[5,75,113,141,230,310,345,489]
fig,ax=plt.subplots(2,4,figsize=(20,10))
for a_,i in zip(ax.ravel(),ids):
    im=cv2.imread(FR%i); lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)
    h,_,_=np.histogram2d(lab[...,0].ravel(),lab[...,2].ravel(),bins=[np.arange(0,257,4),np.arange(100,171,1)])
    a_.imshow(np.log1p(h).T,origin='lower',extent=[0,256,100,170],aspect='auto',cmap='magma')
    a_.set_title(f'f{i} L (x) vs b (y)'); a_.axhline(138.5,color='c',lw=0.5); a_.grid(alpha=0.3)
plt.tight_layout(); plt.savefig('sheets/labhist.png',dpi=70)

import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
f=L-2.5*np.abs(b)-1.0*np.abs(a)
np.save('f.npy',f)
cv2.imwrite('dbg_f.png',np.clip(f,0,255).astype(np.uint8))
for name,(u0,v0,u1,v1) in dict(cal_scale=(180,470,205,500),cal_dark=(255,560,275,580),bar=(800,560,830,600),shadow_low=(560,700,575,712),bench=(300,880,340,920),hubwall=(430,690,520,715)).items():
    r=f[v0:v1,u0:u1]; print(name, r.mean().round(1), r.min().round(1), r.max().round(1), 'L',L[v0:v1,u0:u1].mean().round(1),'b',b[v0:v1,u0:u1].mean().round(1))

import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/02.png')
lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
L=lab[...,0]; a=lab[...,1]; b=lab[...,2]
C=np.hypot(a,b)
R=C/np.maximum(L,5)
np.save('feat_L.npy',L); np.save('feat_C.npy',C)
print(np.percentile(R,[1,5,25,50,75,95,99]))
h,e=np.histogram(R.ravel(),bins=40,range=(0,1)); print(h); 
cv2.imwrite('dbg_R.png',np.clip(R*400,0,255).astype(np.uint8))
m=(R<0.27).astype(np.uint8)*255
cv2.imwrite('dbg_m0.png',m)

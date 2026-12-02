import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/02.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128
C=np.hypot(a,b)
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
print('L pct',np.percentile(L,[1,5,25,50,75,95,99]))
print('C pct',np.percentile(C,[1,5,25,50,75,95,99]))
# 2D hist
H,xe,ye=np.histogram2d(L.ravel(),C.ravel(),bins=[20,20],range=[[0,100],[0,50]])
np.set_printoptions(linewidth=250)
print(H.astype(int))
cv2.imwrite('dbg_L.png',np.clip(L*2.55,0,255).astype(np.uint8))
cv2.imwrite('dbg_C.png',np.clip(C*6,0,255).astype(np.uint8))
cv2.imwrite('dbg_b.png',np.clip(b*5+20,0,255).astype(np.uint8))

import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/01.png')
g=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
u0,v0,u1,v1=330,450,600,770
c=g[v0:v1,u0:u1]
S=5
cb=cv2.resize(c,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
hp=cb-cv2.GaussianBlur(cb,(0,0),25*S/5)
e=np.clip(128+hp*6,0,255).astype(np.uint8)
cv2.imwrite('hub_enh.png',e)
# also CLAHE version
cl=cv2.createCLAHE(clipLimit=4.0,tileGridSize=(4,4)).apply(np.clip(cb,0,255).astype(np.uint8))
cv2.imwrite('hub_clahe.png',cl)
h=e.shape[0]
cv2.imwrite('hub_enh_top.png',e[:h//2+100]); cv2.imwrite('hub_enh_bot.png',e[h//2-100:])
print(e.shape)

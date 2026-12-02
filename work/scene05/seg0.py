import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/05.png')
print(im.shape)
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128
C=np.hypot(a,b)
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype(np.float32)
np.save('feat_L.npy',L); np.save('feat_C.npy',C); np.save('feat_b.npy',b)
def norm(x,lo,hi): return np.clip((x-lo)/(hi-lo)*255,0,255).astype(np.uint8)
cv2.imwrite('dbg_L.png',norm(L,0,100)); cv2.imwrite('dbg_C.png',norm(C,0,40)); cv2.imwrite('dbg_b.png',norm(b,-5,35))
# sample stats
for name,(u0,v0,u1,v1) in {'blade0':(350,180,440,300),'hubtop':(380,420,440,450),'bench':(100,100,250,250),'benchdark':(700,650,900,800),'strip':(300,1020,400,1040),'loose':(520,1000,640,1150)}.items():
    print(name,'L',L[v0:v1,u0:u1].mean().round(1),L[v0:v1,u0:u1].std().round(1),'C',C[v0:v1,u0:u1].mean().round(1),C[v0:v1,u0:u1].std().round(1),'b',b[v0:v1,u0:u1].mean().round(1), 'a', a[v0:v1,u0:u1].mean().round(1))

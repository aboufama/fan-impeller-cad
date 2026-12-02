import cv2, numpy as np
im=cv2.imread('/home/user/fan-cad/photos/01.png')
print(im.shape)
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
chroma=np.hypot(a,b)
# stats in sample regions
def st(name,u0,v0,u1,v1):
    print(name,'L',L[v0:v1,u0:u1].mean().round(1),'a',a[v0:v1,u0:u1].mean().round(1),'b',b[v0:v1,u0:u1].mean().round(1),'S',hsv[v0:v1,u0:u1,1].mean().round(1),'V',hsv[v0:v1,u0:u1,2].mean().round(1))
st('blade top',470,360,540,440)
st('hub wall',430,680,520,720)
st('bench',300,880,340,920)
st('bench2',600,300,640,330)
st('caliper',90,400,150,440)
st('steelbar',850,600,900,650)
st('blade right',650,480,750,560)
st('blade lowleft',180,700,280,760)
st('marked',420,800,500,840)
cv2.imwrite('dbg_chroma.png',np.clip(chroma*4,0,255).astype(np.uint8))
cv2.imwrite('dbg_L.png',L.astype(np.uint8))
cv2.imwrite('dbg_b.png',np.clip(b*4+128,0,255).astype(np.uint8))

import cv2, numpy as np
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'; O='/home/user/fan-cad/work/profiles/'
im=cv2.imread(P+'09.png')
x0,y0,x1,y1=500,630,760,900
c=im[y0:y1,x0:x1]
s=5
c=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
# unsharp mask at blur scale
f=c.astype(np.float32)
bl=cv2.GaussianBlur(f,(0,0),s*3.0)
u=np.clip(f+2.0*(f-bl),0,255).astype(np.uint8)
for rot,name in [(cv2.ROTATE_90_COUNTERCLOCKWISE,'ccw'),(cv2.ROTATE_90_CLOCKWISE,'cw')]:
    cv2.imwrite(O+f'p09_bench_rot_{name}.png',cv2.rotate(u,rot))
    cv2.imwrite(O+f'p09_bench_rotraw_{name}.png',cv2.rotate(c,rot))
print(c.shape)

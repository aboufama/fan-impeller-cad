import cv2, numpy as np
from p06_p09_lib import *
bgr,L,a,b,C=load('09.png')
x0,y0,x1,y1=430,450,600,790
s=5
def vis(m,lo,hi):
    v=np.clip((m[y0:y1,x0:x1]-lo)/(hi-lo),0,1)
    v=cv2.resize((v*255).astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(v,cv2.COLOR_GRAY2BGR)
pan=np.hstack([grid(crop_up(bgr,x0,y0,x1,y1,s),x0,y0,x1,y1,s),grid(vis(C,0,40),x0,y0,x1,y1,s),grid(vis(L,30,100),x0,y0,x1,y1,s)])
cv2.imwrite(O+'p09_maps.png',pan)
print(pan.shape)
for y in [500,540,580,620,660,700,740]:
    row=C[y,455:560]
    print(y,' '.join(f'{v:3.0f}' for v in row[::3]))

import cv2, numpy as np, sys
cv2.setNumThreads(1)
P='/home/user/fan-cad/photos/'
def crop(name, x0,y0,x1,y1, z, out, grid=0):
    im=cv2.imread(P+name)
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
    if grid:
        for x in range((x0//grid+1)*grid,x1,grid):
            X=int((x-x0+0.5)*z); cv2.line(c,(X,0),(X,c.shape[0]),(0,255,255),1)
            cv2.putText(c,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
        for y in range((y0//grid+1)*grid,y1,grid):
            Y=int((y-y0+0.5)*z); cv2.line(c,(0,Y),(c.shape[1],Y),(0,255,255),1)
            cv2.putText(c,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
    cv2.imwrite(out,c); print(out,c.shape)
crop('12.png',425,580,555,725,8,'p12_z_top.png')
crop('12.png',440,700,560,860,8,'p12_z_bot.png')
crop('13.png',420,715,540,860,8,'p13_z_top.png')
crop('13.png',470,840,580,990,8,'p13_z_bot.png')
crop('12.png',420,570,570,870,4,'p12_z_grid.png',grid=20)
crop('13.png',410,710,590,1000,4,'p13_z_grid.png',grid=20)

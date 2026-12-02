import cv2, sys, numpy as np
def gridcrop(x0,y0,x1,y1,scale,out,src='/home/user/fan-cad/photos/02.png',step=10,img=None):
    im=cv2.imread(src) if img is None else img
    c=im[y0:y1,x0:x1]
    c=cv2.resize(c,None,fx=scale,fy=scale,interpolation=cv2.INTER_LANCZOS4)
    for x in range((x0//step+1)*step,x1,step):
        X=int(round((x-x0+0.5)*scale-0.5))
        big=(x%50==0)
        cv2.line(c,(X,0),(X,c.shape[0]-1),(0,255,255) if big else (120,120,120),1)
        if big: cv2.putText(c,str(x),(X+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    for y in range((y0//step+1)*step,y1,step):
        Y=int(round((y-y0+0.5)*scale-0.5))
        big=(y%50==0)
        cv2.line(c,(0,Y),(c.shape[1]-1,Y),(0,255,255) if big else (120,120,120),1)
        if big: cv2.putText(c,str(y),(2,Y-2),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    cv2.imwrite(out,c)
if __name__=='__main__':
    a=sys.argv
    gridcrop(int(a[1]),int(a[2]),int(a[3]),int(a[4]),float(a[5]),a[6])

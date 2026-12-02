import cv2, numpy as np, sys
from lib import *
def zoom(name,x0,y0,x1,y1,s,conts,cols=None,out=None,grid=10,closed=True,img=None,thick=1):
    im=load() if img is None else img
    cv=up(im,x0,y0,x1,y1,s)
    for x in range((x0//grid+1)*grid,x1,grid):
        X=int(round((x-x0+0.5)*s-0.5)); cv2.line(cv,(X,0),(X,6),(0,255,255),1)
        cv2.putText(cv,str(x),(X+2,16),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,200,255),1)
    for y in range((y0//grid+1)*grid,y1,grid):
        Y=int(round((y-y0+0.5)*s-0.5)); cv2.line(cv,(0,Y),(6,Y),(0,255,255),1)
        cv2.putText(cv,str(y),(8,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,200,255),1)
    for i,c in enumerate(conts):
        col=(0,0,255) if cols is None else cols[i]
        draw_poly(cv,c,x0,y0,s,col,closed if not isinstance(closed,list) else closed[i],thick)
    cv2.imwrite(out or f'z_{name}.png',cv)
if __name__=='__main__':
    a=sys.argv
    c=np.load(a[7]) if len(a)>7 else np.load('cont_fan_ref.npy')
    zoom(a[1],int(a[2]),int(a[3]),int(a[4]),int(a[5]),float(a[6]),[c])

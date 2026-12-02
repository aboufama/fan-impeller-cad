import cv2, numpy as np
from lib import *
from hub1 import fit_ring, ring_points, L
im=load()
D,pD=fit_ring(dict(cx=393,cy=356.5,a=81,b=73.5,theta_deg=0),name='D')
E,pE=fit_ring(dict(cx=397,cy=358.5,a=49,b=42.5,theta_deg=0),name='E')
np.save('tmp_DE.npy',dict(D=D,E=E,pD=pD,pE=pE),allow_pickle=True)
def view(name,x0,y0,x1,y1,s,ells,pts=None):
    cv=up(im,x0,y0,x1,y1,s)
    cols=[(0,255,0),(255,0,0),(0,0,255),(0,255,255),(255,0,255),(255,255,0)]
    for i,e in enumerate(ells): draw_ellipse(cv,e,x0,y0,s,cols[i%6],1,n=2000)
    if pts is not None:
        for i,p in enumerate(pts): draw_pts(cv,p,x0,y0,s,cols[i%6],1)
    for x in range((x0//10+1)*10,x1,10):
        X=int(round((x-x0+0.5)*s-0.5)); cv2.line(cv,(X,0),(X,6),(0,255,255),1); cv2.putText(cv,str(x),(X+2,16),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,200,255),1)
    for y in range((y0//10+1)*10,y1,10):
        Y=int(round((y-y0+0.5)*s-0.5)); cv2.line(cv,(0,Y),(6,Y),(0,255,255),1); cv2.putText(cv,str(y),(8,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,200,255),1)
    cv2.imwrite(f'z_{name}.png',cv)
if __name__=='__main__':
    view('D_bottom',330,410,460,446,10,[D])
    view('D_ul',296,262,400,330,10,[D])
    view('D_right',440,290,490,420,9,[D])

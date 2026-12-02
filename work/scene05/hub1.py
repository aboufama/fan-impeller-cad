import cv2, numpy as np
from lib import *
from ell import *
from tiles import draw
im,L,C=load()
G=cv2.GaussianBlur(L,(0,0),0.8)
def show(name,pts_list,ells,box=(370,310,670,650),s=4,lo=120,hi=250):
    # overlay points (dots) and ellipses on enhanced crop
    u0,v0,u1,v1=box
    c=im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-lo)/(hi-lo),0,1)*255
    c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    cols=[(0,0,255),(0,200,0),(255,0,0),(255,0,255),(0,200,255),(255,255,0)]
    for i,e in enumerate(ells):
        Q=((ell_pts(e,np.linspace(0,2*np.pi,721))-[u0,v0]+0.5)*s).astype(np.int32)
        cv2.polylines(c,[Q.reshape(-1,1,2)],True,cols[i%6],1,cv2.LINE_AA)
    for i,P in enumerate(pts_list):
        for q in ((np.asarray(P)-[u0,v0]+0.5)*s).astype(int): cv2.circle(c,(int(q[0]),int(q[1])),1,cols[(i+3)%6],-1)
    cv2.imwrite(name,c)
if __name__=='__main__':
    e0=np.array([496,463,101,99.5,0.0])
    t_far=np.arange(150,331,1.0); t_near=np.r_[np.arange(-30,150,1.0)]
    Pf,cf,of,vf,_=trace(G,e0,t_far,win=(-6,6),polarity=+1,mode='step')
    Pn,cn,on,vn,_=trace(G,e0,t_near,win=(-5,5),mode='valley',min_con=1.0)
    print('far valid',vf.mean(),'near valid',vn.mean())
    print('far offsets',np.round(of[::10],1)); print('near offsets',np.round(on[::10],1))
    show('h_recess_top0.png',[Pf[vf],Pn[vn]],[e0])

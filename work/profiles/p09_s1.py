# photo 09, step 1: straighten along a hand-seeded centre polyline and look (no measurements yet)
import cv2, numpy as np
cv2.setNumThreads(1)
from p06_p09_lib import *
bgr,L,a,b,C=load('09.png')
seed=np.array([(471,470),(473,478),(478,520),(486,555),(494,585),(503,615),(511,645),(518,675),(523,705),(525,735),(524,760),(522,772)],float)
# smooth the seed with a parametric spline
from scipy.interpolate import splprep, splev
tck,u=splprep(seed.T,s=4.0,k=3)
uu=np.linspace(0,1,800)
pts=np.array(splev(uu,tck)).T
cl,s=resample_polyline(pts,0.5)
np.save(O+'p09_seed_cl.npy',cl)
half=30
chan=[]
for ch in range(3):
    st,offs,n=straighten(bgr[...,ch].astype(np.float32),cl,half,0.25,order=3)
    chan.append(st)
S=np.clip(np.stack(chan,-1),0,255).astype(np.uint8)
Ls,_,_=straighten(L,cl,half,0.25,order=1); Cs,_,_=straighten(C,cl,half,0.25,order=1)
np.savez(O+'p09_straight_seed.npz',S=S,L=Ls,C=Cs,offs=offs,cl=cl,s=s,n=n)
# view: rows = station (0.5 px), cols = offset (0.25 px).  make 6x: fy=3, fx=1.5 ; then rotate so station runs left->right
def show(img,name):
    v=cv2.resize(img,None,fx=1.5,fy=3,interpolation=cv2.INTER_LINEAR)
    v=np.ascontiguousarray(np.rot90(v,1))
    h,w=v.shape[:2]
    for st_px in range(0,int(s[-1]),10):
        X=int(st_px*6); cv2.line(v,(X,0),(X,6 if st_px%50 else 14),(0,0,255),1)
        if st_px%50==0: cv2.putText(v,str(st_px),(X+2,26),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    for o in range(-half,half+1,10):
        Y=int((half-o)*6); cv2.line(v,(0,Y),(10,Y),(0,0,255),1); cv2.putText(v,str(o),(12,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    cv2.imwrite(O+name+'_a.png',v[:,:w//2]); cv2.imwrite(O+name+'_b.png',v[:,w//2:])
    print(name,v.shape)
show(S,'p09_st0')
print('arc len',s[-1],'n0',n[0],'n_end',n[-1])

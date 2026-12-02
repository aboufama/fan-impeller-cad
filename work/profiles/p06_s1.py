# photo 06, step 1: straighten the (defocused) held strip along a hand-seeded centre polyline and look
import cv2, numpy as np
cv2.setNumThreads(1)
from p06_p09_lib import *
from p09_show import show
from scipy.interpolate import splprep, splev
bgr,L,a,b,C=load('06.png')
seed=np.array([(358,410),(361.5,430),(366.5,450),(369,470),(373.5,500),(385,540),(401,580),(416,610),(431,640),(449,680),(469,720),(488,760),(499,800),(503,830),(500,855),(493,875),(487,890)],float)
tck,u=splprep(seed.T,s=30.0,k=3)
pts=np.array(splev(np.linspace(0,1,1200),tck)).T
cl,s=resample_polyline(pts,0.5)
half=60
chan=[]
for ch in range(3):
    st,offs,n=straighten(bgr[...,ch].astype(np.float32),cl,half,0.25,order=1); chan.append(st)
S=np.clip(np.stack(chan,-1),0,255).astype(np.uint8)
Ls,_,_=straighten(L,cl,half,0.25,order=1); Cs,_,_=straighten(C,cl,half,0.25,order=1)
np.savez(O+'p06_straight_seed.npz',S=S,L=Ls,C=Cs,offs=offs,cl=cl,s=s,n=n)
print('arc',s[-1],'n0',n[0],'(+offset toward','left' if n[0,0]<0 else 'right',')')
show(S,s[-1],'p06_st0',-half,half,zx=3,k=2)

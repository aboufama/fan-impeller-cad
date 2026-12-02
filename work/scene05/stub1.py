import numpy as np, cv2
from lib import *
from tiles import draw
im,L,C_=load()
C=np.load('cont_fan_final.npy')
G=cv2.GaussianBlur(L,(0,0),0.8)
seg=C[1190:1284]           # outer (bench-side) boundary of the stub band, from its upper-right end to its lower-left end
# inward normal: contour is clockwise on screen -> outward normal = (T_v,-T_u); inward = -(...)
T=np.gradient(ndi_s:=np.c_[np.convolve(seg[:,0],np.ones(5)/5,'same'),np.convolve(seg[:,1],np.ones(5)/5,'same')],axis=0)
T/=np.hypot(T[:,0],T[:,1])[:,None]
Nin=-np.c_[T[:,1],-T[:,0]]
s=np.arange(2.5,16,0.25)
inner=[];width=[];prof_all=[]
for P,N in zip(seg[3:-3],Nin[3:-3]):
    prof=cubic(G,P[0]+N[0]*s,P[1]+N[1]*s)
    g=np.gradient(prof,0.25)
    k=np.argmin(g)       # steepest darkening going inward (bright stub face -> grey wall)
    inner.append(P+N*s[k]); width.append(s[k]); prof_all.append(prof)
inner=np.array(inner); width=np.array(width)
wm=np.median(width)
print('stub band width px: median',wm.round(2),'min',width.min().round(2),'max',width.max().round(2))
print(np.round(width[::6],1))
print('mean L on band',np.mean([p[(s>3)&(s<6)].mean() for p in prof_all]).round(1),'wall beyond',np.mean([p[(s>12)].mean() for p in prof_all]).round(1))
np.save('stub_inner.npy',inner); np.save('stub_outer.npy',seg)
draw([seg,inner],(520,550,650,665),8,'z_stub.png',lo=30,hi=245,closed=False)

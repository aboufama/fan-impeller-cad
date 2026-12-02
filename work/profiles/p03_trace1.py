import cv2, numpy as np, json
from scipy.ndimage import gaussian_filter
from p03_p04_lib import *
im,L,C,a,b=load('03')
A=np.array([236.,508.]); B=np.array([458.,682.])   # straight guide line through the strip (fingers -> free end), generous
Ln=np.linalg.norm(B-A); ex=(B-A)/Ln
sg=np.arange(0,Ln,0.5); cg=A+np.outer(sg,ex); ng=np.tile([-ex[1],ex[0]],(len(sg),1))
Cs=gaussian_filter(C,2.0); 
SCg,offs=straighten(Cs,cg,ng,half=30,dn=0.5)
path=dp_ridge(-SCg,max_step=1,smooth_pen=0.3)
o=offs[path]
# smooth
spl=UnivariateSpline(sg,o,k=3,s=len(sg)*0.6)
c0=cg+spl(sg)[:,None]*ng
c,s=resample_arclen(c0,0.5)
t,n=tangents_normals(c,sm=12)
half=26
SL,offs=straighten(L,c,n,half=half,dn=0.25)
SC,_=straighten(C,c,n,half=half,dn=0.25)
chs=[straighten(im[...,i].astype(np.float32),c,n,half=half,dn=0.25)[0] for i in range(3)]
rgb=np.transpose(np.dstack(chs).clip(0,255).astype(np.uint8),(1,0,2))
np.savez(O+'p03_straight1.npz',c=c,s=s,t=t,n=n,SL=SL,SC=SC,offs=offs,rgb=rgb)
sc=6
big=cv2.resize(rgb,(int(len(s)*0.5*sc),int(len(offs)*0.25*sc)),interpolation=cv2.INTER_CUBIC)
for sv in range(0,int(s[-1]),20):
    cv2.putText(big,str(sv),(int(sv*sc),12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),1); cv2.line(big,(int(sv*sc),14),(int(sv*sc),22),(0,0,0),1)
for o_ in (-10,0,10):
    y=int((o_-offs[0])*sc); big[y,::10]=(0,0,255)
h=big.shape[1]//2
cv2.imwrite(O+'p03_straight1_a.png',big[:,:h+60]); cv2.imwrite(O+'p03_straight1_b.png',big[:,h-60:])
print(big.shape,'s range',s[-1])
x0,y0,x1,y1=(200,460,500,720)
ov=cv2.resize(im[y0:y1,x0:x1],None,fx=4,fy=4,interpolation=cv2.INTER_LANCZOS4)
for p in c[::4]:
    cv2.circle(ov,(int(round((p[0]-x0)*4+1.5)),int(round((p[1]-y0)*4+1.5))),1,(0,0,255),-1)
cv2.imwrite(O+'p03_init.png',ov)

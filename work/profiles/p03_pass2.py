"""Photo 03 pass 2: reference curve rebuilt from the pass-1 top edge (+6.2 px), linearly extended; re-straighten and re-detect edges."""
import cv2, numpy as np
from scipy.ndimage import percentile_filter
from p03_p04_lib import *
im,L,C,a_,b_=load('03')
d=np.load(O+'p03_straight1.npz'); offs=d['offs']; s=d['s']; c=d['c']; n=d['n']
e=np.load(O+'p03_edges2.npz'); topL=e['topL']; topC=e['topC']
top=np.where(s>=38,topL,topC)
ok=(s>=24)&(s<=262)&np.isfinite(top)
spl=robust_spline(s[ok],top[ok],s_factor=0.25)
sref=np.arange(24,262.01,0.5)
ci=np.c_[np.interp(sref,s,c[:,0]),np.interp(sref,s,c[:,1])]
ni=np.c_[np.interp(sref,s,n[:,0]),np.interp(sref,s,n[:,1])]; ni/=np.linalg.norm(ni,axis=1)[:,None]
c2=ci+(spl(sref)+6.2)[:,None]*ni
c2=extend_curve(c2,60,60,fitlen=30)
c2,s2=resample_arclen(c2,0.5)
t2,n2=tangents_normals(c2,sm=12)
half=26
SL,offs=straighten(L,c2,n2,half=half,dn=0.25)
SC,_=straighten(C,c2,n2,half=half,dn=0.25)
chs=[straighten(im[...,i].astype(np.float32),c2,n2,half=half,dn=0.25)[0] for i in range(3)]
rgb=np.transpose(np.dstack(chs).clip(0,255).astype(np.uint8),(1,0,2))
N=len(s2)
SLp=percentile_filter(SL,85,size=(17,1))
topL=np.full(N,np.nan); topC=np.full(N,np.nan); botC=np.full(N,np.nan); cmin=np.full(N,np.nan); plat=np.full(N,np.nan)
for k in range(N):
    p=SLp[k]
    pl=np.max(p[(offs>-5)&(offs<4)]); bg=np.median(SL[k][(offs<-14)&(offs>-22)]); plat[k]=pl
    ib=np.argmax(np.where((offs>-5)&(offs<4),p,-1))
    topL[k]=cross(p,offs,0.5*(pl+bg),ib,-1)
    pc=SC[k]; cm=np.min(pc[(offs>-5)&(offs<8)]); cmin[k]=cm
    cbT=np.median(pc[(offs<-14)&(offs>-22)]); cbB=np.median(pc[(offs>18)&(offs<26)])
    ic=np.argmin(np.where((offs>-5)&(offs<8),pc,99))
    topC[k]=cross(pc,offs,0.5*(cm+cbT),ic,-1); botC[k]=cross(pc,offs,0.5*(cm+cbB),ic,+1)
np.savez(O+'p03_straight2.npz',c=c2,s=s2,t=t2,n=n2,SL=SL,SC=SC,offs=offs,rgb=rgb,topL=topL,topC=topC,botC=botC,cmin=cmin,plat=plat)
for k in range(0,N,16):
    print(f's={s2[k]:5.1f} topL={topL[k]:6.2f} topC={topC[k]:6.2f} botC={botC[k]:6.2f} plat={plat[k]:.0f} cmin={cmin[k]:.0f}')
sc=6
big=cv2.resize(rgb,(int(N*0.5*sc),int(len(offs)*0.25*sc)),interpolation=cv2.INTER_CUBIC)
for arr,col in ((topL,(0,0,255)),(topC,(0,220,220)),(botC,(0,160,0))):
    for k in range(N):
        if np.isfinite(arr[k]): cv2.circle(big,(int(round(s2[k]*sc)),int(round((arr[k]-offs[0])*sc))),1,col,-1)
for sv in range(0,int(s2[-1]),20):
    cv2.putText(big,str(sv),(int(sv*sc),12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),1); cv2.line(big,(int(sv*sc),14),(int(sv*sc),22),(0,0,0),1)
h=big.shape[1]//2
cv2.imwrite(O+'p03_straight2_edges_a.png',big[:,:h+60]); cv2.imwrite(O+'p03_straight2_edges_b.png',big[:,h-60:])

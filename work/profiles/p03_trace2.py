import cv2, numpy as np
from scipy.ndimage import percentile_filter, median_filter, gaussian_filter1d
from p03_p04_lib import *
d=np.load(O+'p03_straight1.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']; c=d['c']; n=d['n']; rgb=d['rgb']
N=len(s); i0=np.argmin(np.abs(offs+2))
SLp=percentile_filter(SL,85,size=(17,1))       # along-s high percentile: bridges ink blobs narrower than ~8 px
topL=np.full(N,np.nan); topC=np.full(N,np.nan); botC=np.full(N,np.nan); botL=np.full(N,np.nan); plat=np.full(N,np.nan); bg=np.full(N,np.nan); cmin=np.full(N,np.nan)
for k in range(N):
    p=SLp[k]
    pl=np.max(p[(offs>-8)&(offs<2)]); b_=np.median(SL[k][(offs<-17)&(offs>-25)])
    plat[k]=pl; bg[k]=b_
    ib=np.argmax(np.where((offs>-8)&(offs<2),p,-1))
    topL[k]=cross(p,offs,0.5*(pl+b_),ib,-1)
    bb=np.median(SL[k][(offs>17)&(offs<25)])
    botL[k]=cross(p,offs,0.5*(pl+bb),ib,+1)
    pc=SC[k]; cm=np.min(pc[(offs>-8)&(offs<6)]); cmin[k]=cm
    cbT=np.median(pc[(offs<-17)&(offs>-25)]); cbB=np.median(pc[(offs>17)&(offs<25)])
    ic=np.argmin(np.where((offs>-8)&(offs<6),pc,99))
    topC[k]=cross(pc,offs,0.5*(cm+cbT),ic,-1); botC[k]=cross(pc,offs,0.5*(cm+cbB),ic,+1)
np.savez(O+'p03_edges2.npz',topL=topL,topC=topC,botC=botC,botL=botL,plat=plat,bg=bg)
for k in range(0,N,16):
    print(f's={s[k]:5.1f} topL={topL[k]:6.2f} topC={topC[k]:6.2f} botL={botL[k]:6.2f} botC={botC[k]:6.2f} plat={plat[k]:.0f} bg={bg[k]:.0f} cmin={cmin[k]:.0f}')
sc=6
big=cv2.resize(rgb,(int(N*0.5*sc),int(len(offs)*0.25*sc)),interpolation=cv2.INTER_CUBIC)
def Y(o): return (o-offs[0])*sc
for arr,col in ((topL,(0,0,255)),(topC,(0,220,220)),(botC,(0,160,0)),(botL,(255,0,0))):
    for k in range(N):
        if np.isfinite(arr[k]): cv2.circle(big,(int(round(s[k]*sc)),int(round(Y(arr[k])))),1,col,-1)
for sv in range(0,int(s[-1]),20):
    cv2.putText(big,str(sv),(int(sv*sc),12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),1); cv2.line(big,(int(sv*sc),14),(int(sv*sc),22),(0,0,0),1)
h=big.shape[1]//2
cv2.imwrite(O+'p03_straight1_edges_a.png',big[:,:h+60]); cv2.imwrite(O+'p03_straight1_edges_b.png',big[:,h-60:])

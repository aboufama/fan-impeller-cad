import cv2, numpy as np, json
from scipy.ndimage import percentile_filter, median_filter, uniform_filter1d
from p03_p04_lib import *
d=np.load(O+'p04_straight2.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']; c=d['c']; n=d['n']; rgb=d['rgb']
dn=offs[1]-offs[0]
SLp=percentile_filter(SL,85,size=(13,1))
SLm=median_filter(SL,size=(5,1))
i0=np.argmin(np.abs(offs))
N=len(s)
top=np.full(N,np.nan); bot_in=np.full(N,np.nan); bot_out=np.full(N,np.nan); silT=np.full(N,np.nan); silB=np.full(N,np.nan)
plat=np.full(N,np.nan); bgT=np.full(N,np.nan); bgB=np.full(N,np.nan); gray=np.full(N,np.nan)
for k in range(N):
    p=SLp[k]
    pl=np.percentile(p[(offs>-6)&(offs<5)],80); bg=np.median(SL[k][(offs>-22)&(offs<-14)])
    plat[k]=pl; bgT[k]=bg
    ib=np.argmax(np.where((offs>-7)&(offs<2),p,-1))
    top[k]=cross(p,offs,0.5*(pl+bg),ib,-1)
    # bottom of white: (a) inside-out on p85 profile; (b) outside-in on per-row median profile
    lev=0.5*(pl+52)
    bot_in[k]=cross(p,offs,lev,ib,+1)
    iout=np.argmin(np.abs(offs-16))
    bot_out[k]=cross(SLm[k],offs,lev,iout,-1)
    silT[k]=cross(SC[k],offs,17.5,i0,-1); silB[k]=cross(SC[k],offs,17.5,i0,+1)
np.savez(O+'p04_edges4.npz',top=top,bot_in=bot_in,bot_out=bot_out,silT=silT,silB=silB,plat=plat,bgT=bgT)
for k in range(0,N,16):
    print(f's={s[k]:5.1f} top={top[k]:6.2f} silT={silT[k]:6.2f} bot_in={bot_in[k]:6.2f} bot_out={bot_out[k]:6.2f} silB={silB[k]:6.2f} plat={plat[k]:.0f} bg={bgT[k]:.0f}')
# enlarged straightened view in 2 halves, 6 px per src px both directions
sc=6
big=cv2.resize(rgb,(int(N*0.5*sc),int(len(offs)*dn*sc)),interpolation=cv2.INTER_CUBIC)
def X(sv): return sv*sc
def Y(o): return (o-offs[0])*sc
for arr,col in ((top,(0,0,255)),(bot_in,(255,0,0)),(bot_out,(255,0,255)),(silB,(0,160,0)),(silT,(0,220,220))):
    for k in range(N):
        if np.isfinite(arr[k]): cv2.circle(big,(int(round(X(s[k]))),int(round(Y(arr[k])))),1,col,-1)
for sv in range(0,int(s[-1]),20):
    cv2.putText(big,str(sv),(int(X(sv)),12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),1)
    cv2.line(big,(int(X(sv)),14),(int(X(sv)),22),(0,0,0),1)
h=big.shape[1]//2
cv2.imwrite(O+'p04_straight2_edges_a.png',big[:,:h+60]); cv2.imwrite(O+'p04_straight2_edges_b.png',big[:,h-60:])
print(big.shape)

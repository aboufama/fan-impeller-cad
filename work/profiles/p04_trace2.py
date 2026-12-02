import cv2, numpy as np, json
from scipy.ndimage import percentile_filter, median_filter
from p03_p04_lib import *
d=np.load(O+'p04_straight1.npz'); SL=d['SL']; SC=d['SC']; offs=d['offs']; s=d['s']; c=d['c']; n=d['n']
dn=offs[1]-offs[0]
def cross(profile, offs, level, i_from, direction, rising):
    """first crossing of 'level' starting at index i_from moving in 'direction' (+1/-1). returns sub-sample offset."""
    i=i_from
    while 0<=i+direction<len(profile):
        a=profile[i]; b=profile[i+direction]
        if (a-level)*(b-level)<=0 and a!=b:
            f=(level-a)/(b-a)
            return offs[i]+f*direction*(offs[1]-offs[0])
        i+=direction
    return np.nan
# along-s aggregated versions
win=13  # samples along s (0.5px each) -> 6.5 px
SLp=percentile_filter(SL,85,size=(win,1))
SLm=median_filter(SL,size=(7,1))
i0=np.argmin(np.abs(offs-0))
top=np.full(len(s),np.nan); botw=np.full(len(s),np.nan); botg=np.full(len(s),np.nan); topC=np.full(len(s),np.nan)
plat=np.full(len(s),np.nan); bgT=np.full(len(s),np.nan)
for k in range(len(s)):
    p=SLp[k]
    # plateau = 85th pct of profile within +-6 px ; bg top = median of offsets -20..-14
    pl=np.percentile(p[(offs>-7)&(offs<5)],80); bg=np.median(SL[k][(offs>-21)&(offs<-15)])
    plat[k]=pl; bgT[k]=bg
    lev=0.5*(pl+bg)
    # search top edge going outward (negative offsets) from the brightest point
    ib=np.argmax(np.where((offs>-9)&(offs<3),p,-1))
    top[k]=cross(p,offs,lev,ib,-1,False)
    # white/gray or white/bg lower edge on median profile: level between plateau and 55
    pm=SLm[k]
    levb=0.5*(pl+52)
    botw[k]=cross(SLp[k],offs,levb,ib,+1,False)
    # chroma silhouette
    pc=SC[k]
    topC[k]=cross(pc,offs,17.5,i0,-1,True)
    botg[k]=cross(pc,offs,17.5,i0,+1,True)
np.savez(O+'p04_edges2.npz',top=top,botw=botw,botg=botg,topC=topC,plat=plat,bgT=bgT)
np.set_printoptions(linewidth=250,precision=1,suppress=True)
for k in range(0,len(s),20):
    print(f's={s[k]:5.1f} top={top[k]:6.2f} topC={topC[k]:6.2f} botw={botw[k]:6.2f} botg={botg[k]:6.2f} thick={botw[k]-top[k]:5.2f} plat={plat[k]:.0f} bg={bgT[k]:.0f}')
# draw on straightened image
rgb=cv2.imread(O+'p04_straight1.png')
def yo(o): return (o-offs[0])/dn*2
for k in range(len(s)):
    x=int(k*2)
    for arr,col in ((top,(0,0,255)),(botw,(255,0,0)),(botg,(0,200,0)),(topC,(0,200,200))):
        if np.isfinite(arr[k]): cv2.circle(rgb,(x,int(round(yo(arr[k])))),0,col,-1)
cv2.imwrite(O+'p04_straight1_edges.png',rgb)

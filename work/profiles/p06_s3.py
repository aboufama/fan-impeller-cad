# photo 06, step 3: weak-cue centre of the grey (inked sawn face) core where the band crosses the white bench strips,
# then one smooth centre line through chroma-dip centres (s<=215) + grey-core ridge (gap) + free-end estimate.
import cv2, numpy as np
cv2.setNumThreads(1)
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from scipy.interpolate import LSQUnivariateSpline
from p09_show import show
O='/home/user/fan-cad/work/profiles/'
d=np.load(O+'p06_straight_seed.npz'); offs=d['offs']; s=d['s']; L=d['L']; C=d['C']; cl=d['cl']; n=d['n']; S=d['S']
rows=np.load(O+'p06_s2_rows.npy')
ok=(rows[:,8]>0)&(rows[:,0]>=12)&(rows[:,0]<=214)
sA=rows[ok,0]; cA=rows[ok,3]; wA=rows[ok,4]
print('chroma-dip zone: n=%d width median %.1f (p10 %.1f p90 %.1f)'%(ok.sum(),np.median(wA),*np.percentile(wA,[10,90])))
# --- gap: grey core ridge. smooth L strongly along the station (8 px) and mildly across (2 px)
Ls=gaussian_filter(L,(16,8))
gap=[]
for st in np.arange(232,422,2.0):
    i=int(round(st/0.5))
    # window follows the expected core: between -8 and +15, but stay below the sharp 5|X gap line
    win=(offs>=-8)&(offs<=15)
    prof=Ls[i,win]; o=offs[win]
    deficit=np.clip(94.0-prof,0,None)
    if deficit.sum()<1e-3: continue
    # centroid of the upper 60% of the deficit
    dd=np.clip(deficit-0.4*deficit.max(),0,None)
    gap.append((st,(dd*o).sum()/dd.sum(),deficit.max()))
gap=np.array(gap)
np.save(O+'p06_s3_gap.npy',gap)
for g in gap[::8]: print('gap s=%5.1f core offset %+5.1f  deficit %4.1f'%tuple(g))
# --- free end: left chroma half-level minus half band width (11 px), s in 424..446
end=rows[(rows[:,0]>=424)&(rows[:,0]<=446)]
h0=0.5*np.median(wA[(sA>150)])
print('half width used at free end h0=%.1f'%h0)
sE=end[:,0]; cE=end[:,1]-h0
print('free-end centre estimates',np.c_[sE,cE][::4])
# --- combine
sAll=np.r_[sA,gap[:,0],sE]; cAll=np.r_[cA,gap[:,1],cE]
wAll=np.r_[np.ones(len(sA)),0.15*np.ones(len(gap)),0.3*np.ones(len(sE))]
knots=[60,110,160,215,300,380]
sp=LSQUnivariateSpline(sAll,cAll,knots,k=3,w=wAll)
for it in range(3):
    r=cAll-sp(sAll); sig=1.4826*np.median(np.abs(r[:len(sA)]))+1e-3
    w2=wAll*np.where(np.abs(r)<np.where(np.arange(len(r))<len(sA),3*sig,12),1,0.05)
    sp=LSQUnivariateSpline(sAll,cAll,knots,k=3,w=w2)
r=cAll-sp(sAll)
print('resid rms: chroma zone %.2f px, gap %.2f px, end %.2f px'%(np.sqrt(np.mean(r[:len(sA)]**2)),np.sqrt(np.mean(r[len(sA):len(sA)+len(gap)]**2)),np.sqrt(np.mean(r[-len(sE):]**2))))
sq=np.arange(12,446.01,1.0)
np.savez(O+'p06_s3_fit.npz',sq=sq,cq=sp(sq),sA=sA,cA=cA,wA=wA,gap=gap,sE=sE,cE=cE,h0=h0)
# visual check in the straightened frame
m=(offs>=-45)&(offs<=45)
show(S[:,m],s[-1],'p06_st1',-45,45,zx=4,k=2,curves=[(sq,sp(sq),(0,0,255)),(sA,cA,(0,255,0)),(gap[:,0],gap[:,1],(255,0,255)),(sE,cE,(255,128,0))])

# recess TOP edge = outer boundary of the sloped-wall band, traced in the image straightened along the dark-line (floor-edge) ellipse
from verify_ell import *
from verify_ell5 import ell_pts_n
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=np.load(D+'verify_ell_traces4.npy',allow_pickle=True).item(); pf=T['pdark']; dark=T['dark']
# binned residuals of the dark line to its single-ellipse fit
d,ang=ell_dist(pf,dark['P'])
print('dark-line residuals to the single ellipse, 30-deg bins (ellipse parameter angle):')
print('  '+'  '.join('%d:%+.2f'%(a0,d[(ang>=a0)&(ang<a0+30)].mean()) for a0 in range(0,360,30)))
tdeg=np.arange(0,360,0.5); offs=np.arange(-12,16.01,0.25)
prof=np.load(D+'verify_ell_profstack.npy').astype(np.float64)
ps=ndi.gaussian_filter1d(prof,4,axis=0,mode='wrap'); 
g=ndi.gaussian_filter1d(ps,0.75/0.25,axis=1,order=1)/0.25        # d/d(offset), + = brighter outward
def dp(R,lam=1.0,maxjump=2):
    n,m=R.shape; cost=np.full((n,m),-1e18); back=np.zeros((n,m),int); cost[0]=R[0]
    for i in range(1,n):
        best=np.full(m,-1e18); arg=np.zeros(m,int)
        for dj in range(-maxjump,maxjump+1):
            sh=np.full(m,-1e18)
            if dj>0: sh[dj:]=cost[i-1][:m-dj]
            elif dj<0: sh[:m+dj]=cost[i-1][-dj:]
            else: sh=cost[i-1].copy()
            sh=sh-lam*abs(dj); upd=sh>best; best[upd]=sh[upd]; arg[upd]=dj
        cost[i]=best+R[i]; back[i]=arg
    j=int(np.argmax(cost[-1])); path=np.zeros(n,int)
    for i in range(n-1,-1,-1):
        path[i]=j
        if i>0: j=j-back[i][j]
    return path
rows=np.arange(int(150/0.5),int(390/0.5))%len(tdeg)
j0=int((2.5+12)/0.25); j1=int((11+12)/0.25)
R=g[rows][:,j0:j1+1]
path=dp(R)
o=np.zeros(len(rows)); st=np.zeros(len(rows))
for i,k in enumerate(path):
    if 0<k<R.shape[1]-1:
        y0,y1,y2=R[i,k-1],R[i,k],R[i,k+1]; den=y0-2*y1+y2; sub=np.clip(0.5*(y0-y2)/den,-1,1) if den<0 else 0
    else: sub=0
    o[i]=offs[j0+k]+sub*0.25; st[i]=R[i,k]
tt=tdeg[rows]
P0,Nn=ell_pts_n(pf,tt); Ptop=P0+o[:,None]*Nn
keep=st>0.4
print('top-edge trace: n=%d kept=%d; gap to dark line by 30-deg sector:'%(len(tt),keep.sum()))
for a0 in range(150,390,30):
    s=(((tt-a0)%360)<30)&keep
    if s.sum(): print('   t %3d..%3d gap %.2f +- %.2f strength %.2f n=%d'%(a0%360,(a0+30)%360,o[s].mean(),o[s].std(),st[s].mean(),s.sum()))
pfree,dfree,inl,sd=fit_robust(Ptop[keep],fscale=0.8)
print('top edge FREE        : c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f sd=%s'%(*pfree,pfree[3]/pfree[2],inl.sum(),len(dfree),np.sqrt(np.mean(dfree[inl]**2)),np.round(sd,2)))
pcon,dcon,inlc,sdc=fit_robust(Ptop[keep],fscale=0.8,fix_shape=(pf[3]/pf[2],pf[4]))
print('top edge [floor shape]: c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f n=%d/%d rms=%.2f sd=%s'%(*pcon,inlc.sum(),len(dcon),np.sqrt(np.mean(dcon[inlc]**2)),np.round(sdc,2)))
print('floor (dark line)     : c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f'%tuple(pf))
print('centre shift top-floor (v): free %.2f  constrained %.2f ; da free %.2f con %.2f ; db free %.2f con %.2f'%(pfree[1]-pf[1],pcon[1]-pf[1],pfree[2]-pf[2],pcon[2]-pf[2],pfree[3]-pf[3],pcon[3]-pf[3]))
np.save(D+'verify_ell_top.npy',dict(P=Ptop[keep],t=tt[keep],gap=o[keep],pfree=pfree,pcon=pcon,d_free=dfree,d_con=dcon,inl_free=inl,inl_con=inlc,sd_free=sd,sd_con=sdc),allow_pickle=True)
def ell_pts(p):
    t=np.radians(np.arange(0,360,0.5)); th=np.radians(p[4]); x=p[2]*np.cos(t); y=p[3]*np.sin(t)
    return np.c_[p[0]+x*np.cos(th)-y*np.sin(th),p[1]+x*np.sin(th)+y*np.cos(th)]
for nm,(u0,v0,u1,v1) in dict(all=(378,495,588,690),).items():
    big,tf=crop_up(u0,v0,u1,v1,6); raw=big.copy()
    dots(big,tf,dark['P'],(0,200,0),0.9); dots(big,tf,Ptop[keep],(0,0,255),0.9)
    fo=raw.copy(); dots(fo,tf,ell_pts(pf),(0,200,0),0.7); dots(fo,tf,ell_pts(pcon),(0,0,255),0.7); dots(fo,tf,ell_pts(pfree),(255,0,255),0.5)
    cv2.imwrite(D+'verify_tiles/ell6_pts.png',big); cv2.imwrite(D+'verify_tiles/ell6_fit.png',fo)

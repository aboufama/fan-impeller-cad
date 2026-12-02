import cv2, numpy as np, json
from scipy import ndimage as ndi
from lib import *
im=load()
L=np.load('feat_L.npy')
Ls=cv2.GaussianBlur(L,(0,0),0.7)
seeds={
 '12':[(166,783.5),(301,806),(308,807.5)],
 '23':[(131,810.5),(318,842),(324,843)],
 '34':[(121,842),(163,857),(231,866),(316,881),(322,882)],
 '45':[(112,875),(118,876.7),(164.7,885.8),(204.7,891.7),(228,896.7),(264.7,906.7),(303,914),(310,915.5)],
 '56':[(104,912),(108,912.5),(153,916.7),(191.3,925.8),(231.3,934),(281.3,941.7),(288,943)],
 '67':[(113,953.5),(121.3,954.7),(171.3,961.7),(204.7,970),(241.3,979),(260.5,984),(266,985.5)],
}
offs=np.arange(-9,9.01,0.25)
res={}
for key,sd in seeds.items():
    p=resample_open(np.array(sd,float),1.0)
    t=np.gradient(p,axis=0); t/=np.hypot(t[:,0],t[:,1])[:,None]
    nrm=np.stack([-t[:,1],t[:,0]],1)   # pointing +v side (toward root / down)
    if nrm[:,1].mean()<0: nrm=-nrm
    P=p[:,None,:]+offs[None,:,None]*nrm[:,None,:]
    prof=cubic(Ls,P.reshape(-1,2)).reshape(len(p),len(offs))
    # DP for min-L path with smoothness
    cost=prof.copy()
    cost[:,np.abs(offs)>6]+=40
    n,m=cost.shape
    acc=cost.copy(); back=np.zeros((n,m),int)
    pen=3.0
    for i in range(1,n):
        best=np.full(m,1e9); bi=np.zeros(m,int)
        for d in range(-2,3):
            sh=np.roll(acc[i-1],d); 
            if d>0: sh[:d]=1e9
            if d<0: sh[d:]=1e9
            v=sh+pen*abs(d)
            upd=v<best; best[upd]=v[upd]; bi[upd]=(np.arange(m)-d)[upd]
        acc[i]=cost[i]+best; back[i]=bi
    k=np.zeros(n,int); k[-1]=np.argmin(acc[-1])
    for i in range(n-1,0,-1): k[i-1]=back[i,k[i]]
    # half-max edges around min
    cen=[];up=[];lo=[];wid=[];dep=[]
    for i in range(n):
        pr=prof[i]; kk=k[i]; lmin=pr[kk]
        # white levels on each side: median of profile 4..8 px away from min on that side
        selu=(offs<offs[kk]-3.5); sell=(offs>offs[kk]+3.5)
        wu=np.percentile(pr[selu],75) if selu.sum()>3 else 85
        wl=np.percentile(pr[sell],75) if sell.sum()>3 else 85
        # walk up (negative offs)
        hu=(lmin+wu)/2; hl=(lmin+wl)/2
        j=kk
        while j>0 and pr[j]<hu: j-=1
        ou=offs[j]+(hu-pr[j])/(pr[j+1]-pr[j])*0.25 if j<kk and pr[j+1]!=pr[j] else offs[j]
        j=kk
        while j<m-1 and pr[j]<hl: j+=1
        ol=offs[j]-(pr[j]-hl)/(pr[j]-pr[j-1])*0.25 if j>kk and pr[j]!=pr[j-1] else offs[j]
        up.append(p[i]+ou*nrm[i]); lo.append(p[i]+ol*nrm[i]); cen.append(p[i]+0.5*(ou+ol)*nrm[i]); wid.append(ol-ou); dep.append(min(wu,wl)-lmin)
    res[key]=dict(seed=p,cen=np.array(cen),up=np.array(up),lo=np.array(lo),wid=np.array(wid),dep=np.array(dep),mn=p+offs[k][:,None]*nrm)
    print(key,len(p),'band width med %.2f  p10 %.2f p90 %.2f  depth med %.1f'%(np.median(wid),np.percentile(wid,10),np.percentile(wid,90),np.median(dep)))
np.save('sep_raw.npy',res,allow_pickle=True)
from zoomc import zoom
conts=[];cols=[]
for key,r in res.items():
    conts+= [r['up'],r['lo'],r['cen']]; cols+=[(0,255,0),(255,128,0),(0,0,255)]
zoom('sepA',95,762,335,872,5.5,conts,cols=cols,closed=False)
zoom('sepB',95,860,335,960,5.5,conts,cols=cols,closed=False)
zoom('sepC',95,900,335,1000,5.5,conts,cols=cols,closed=False)

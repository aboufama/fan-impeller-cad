from verify_edge import *
import sys
c=json.load(open(D+(sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'))); P=np.array(c['points'])
B=resample_closed(P,1.0); N,curv=normals_closed(B,3.0)
th,tg,con,alpha,t=edge_along_normals(B,N)
ig=cv2.imread(D+'mask_ignore.png',0)
inig=ig[np.clip(np.round(B[:,1]).astype(int),0,ig.shape[0]-1), np.clip(np.round(B[:,0]).astype(int),0,ig.shape[1]-1)]>0
ok=np.isfinite(th)&(curv<0.08)&(~inig)&(con>0.05)
print('points',len(B),'valid',ok.sum(),'in ignore',inig.sum(),'nan',np.isnan(th).sum(), 'lowcon', (con<=0.05).sum(), 'highcurv',(curv>=0.08).sum())
for name,v in (('half-level',th),('gradmax',tg)):
    vv=v[ok&np.isfinite(v)]
    print(name,'mean %.3f median %.3f std %.3f robust-std %.3f  |>1px| %d |>2px| %d'%(vv.mean(),np.median(vv),vv.std(),1.4826*np.median(np.abs(vv-np.median(vv))),(np.abs(vv)>1).sum(),(np.abs(vv)>2).sum()))
# per-segment stats
seg=100
print('seg start(u,v)  n  mean_half  mean_grad  std_half  contrast  frac_bad')
for s in range(0,len(B),seg):
    sl=slice(s,min(s+seg,len(B)))
    o=ok[sl]; v=th[sl][o]; g=tg[sl][o&np.isfinite(tg[sl])]
    if len(v)==0: print(s,B[s].round(0),'no valid'); continue
    print('%4d (%5.0f,%5.0f) n=%3d half=%+.2f grad=%+.2f std=%.2f con=%.2f bad=%d'%(s,B[s,0],B[s,1],len(v),v.mean(),g.mean() if len(g) else np.nan,v.std(),np.median(con[sl]),(np.abs(th[sl])>1).sum()+np.isnan(th[sl]).sum()))
np.savez(D+'verify_edge_contour.npz', B=B,N=N,curv=curv,th=th,tg=tg,con=con,inig=inig)

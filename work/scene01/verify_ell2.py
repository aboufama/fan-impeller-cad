from verify_ell import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S=dict(sig_r=1.0,sig_phi=1.0)
res={}
def trace(name,mode,prange,rlo,rhi,lam=1.5,min_st=1.0,**kw):
    resp=response(mode,**kw) if mode!='dark' else response('dark')
    ph,r,st,edge=dp_path(resp,prange,rlo,rhi,lam=lam)
    keep=(~edge)&(st>min_st)
    res[name]=dict(ph=ph[keep],r=r[keep],st=st[keep],P=to_uv(ph[keep],r[keep]))
    return res[name]
A=trace('top_grad_full','grad+',(0,359.5),84,100,**S)
B=trace('top_dark_near','dark',(5,175),84,97)
Cc=trace('floor_dark_far','dark',(185,355),78,93)
Dd=trace('floor_grad_far','grad-',(185,355),78,93,**S)
E=trace('boss_top','grad-',(0,359.5),33,50,**S)
F=trace('boss_base','grad+',(0,180),47,64,lam=3.0,min_st=0.3,sig_r=1.5,sig_phi=2.0)
for nm,T in res.items():
    p,d,inl,sd=fit_robust(T['P']); T['p']=p; T['d']=d; T['inl']=inl
    print('%-16s c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f sd=%s'%(nm,*p,p[3]/p[2],inl.sum(),len(d),np.sqrt(np.mean(d[inl]**2)),np.round(sd,2)))
# residual-vs-angle plots + polar-space r(phi) of traces
fig,ax=plt.subplots(2,1,figsize=(15,8))
for nm,T in res.items():
    ax[0].plot(T['ph'],T['r'],'.',ms=2,label=nm)
    ax[1].plot(T['ph'],T['d'],'.',ms=2,label=nm)
ax[0].legend(fontsize=7,ncol=3); ax[0].grid(True); ax[0].set_ylabel('normalised r'); ax[1].set_ylim(-3,3); ax[1].grid(True); ax[1].set_ylabel('residual to own free fit')
plt.tight_layout(); plt.savefig(D+'verify_tiles/ell_traces.png',dpi=70)
# overlay on 6x crops (top half / bottom half)
for nm,(u0,v0,u1,v1) in dict(top=(380,495,585,560),bot=(380,620,585,685),left=(380,540,440,650),right=(525,540,585,650)).items():
    big,tf=crop_up(u0,v0,u1,v1,8)
    raw=big.copy()
    for key,col in (('top_grad_full',(0,0,255)),('top_dark_near',(0,255,255)),('floor_dark_far',(0,255,0)),('floor_grad_far',(255,128,0))):
        dots(big,tf,res[key]['P'],col,1.0)
    cv2.imwrite(D+'verify_tiles/ell_ov_%s.png'%nm,np.vstack([raw,big]) if raw.shape[1]>raw.shape[0] else np.hstack([raw,big]))
np.save(D+'verify_ell_traces.npy',res,allow_pickle=True)

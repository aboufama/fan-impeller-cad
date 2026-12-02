"""pass 4 (final trace): upper edge -> robust smoothing spline; body thickness model; centre line; image-space curves.
Writes p{name}_trace.npz and check pictures."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

CFG={'10':dict(fit_end=425,         # beyond this the detected edge follows the rounded END of the band, not its side
               vis=(50,448),            # free end = middle of the oblique end edge of the sawn face (upper corner ~438, lower corner ~457)            # (last fully visible station at the fingers, end of the sawn face at the free end)
               vanish=28,               # station where the band disappears between the finger pads
               # stations 166-250: the upper edge lies against a blurred WHITE bench strip: no usable contrast, and the strongest
               # gradient there (seed offset -15) belongs to the blurred background, not to the strip (edge blur 1.3-2.3 px against
               # 0.6-0.9 px elsewhere) -> automatic data dropped.  stations 288-318: the detector locks onto the inner side of the
               # thin cream sliver where the broad face starts to show -> dropped, bridged by the spline.
               nodata=[(166,250),(288,318)],
               # (station, seed offset): faint kink / thin darker corner line in L profiles averaged over 6 px (p10_prof2.png);
               # they agree with a straight interpolation between the reliable data on both sides (-12.0 at 164, -12.5 at 254).
               # +-1.2 px, weight 0.3
               anchors=[(185,-12.0),(200,-12.0),(215,-12.0),(232,-12.2)],
               lowc=[],
               chroma_bg=[(52,135),(366,388)],   # background on the burr side chromatic AND little ink on the face
               inked_bg=[(135,205)],
               ),
     # photo 11: the end edge of the sawn face runs obliquely from ~440 (upper corner) to ~458 (lower corner)
     '11':dict(fit_end=420, vis=(36,449), vanish=24, nodata=[], lowc=[], chroma_bg=[(40,112),(258,338)], inked_bg=[(196,258)])}

def robust_smooth(x,y,w0,sfac,iters=12,huber=1.5):
    w=w0.copy()
    for it in range(iters):
        spl=UnivariateSpline(x,y,w=w,k=3,s=sfac*len(x))
        r=y-spl(x); sig=max(1.4826*np.median(np.abs(r-np.median(r))),0.1)
        w=w0/np.sqrt(np.maximum(1.0,(np.abs(r)/(huber*sig))**2))
    return spl,sig

def run(name):
    cfg=CFG[name]
    z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
    q=np.load(O+f'p{name}_straight1_lab.npz'); SL=q['SL']; SC=q['SC']; offs=q['offs']
    ns,no=SL.shape; dn=offs[1]-offs[0]; s=np.arange(ns)*0.5
    e=np.load(O+f'p{name}_edges1.npz'); up0=e['up'].copy(); B=e['B']; Cb=e['Cb']
    v0,v1=cfg['vis']
    use=(s>=v0)&(s<=cfg['fit_end']); wt=np.ones(ns)
    for a,b in cfg['nodata']: use&=~((s>a)&(s<b))
    anchor=np.zeros(ns,bool)
    # low-contrast stretch: sharper gradient, searched within +-3 px of a spline through the confident data
    spl0,sig0=robust_smooth(s[use & ~np.any([(s>=a)&(s<=b) for a,b in cfg['lowc']] or [np.zeros(ns,bool)],axis=0)],
                            up0[use & ~np.any([(s>=a)&(s<=b) for a,b in cfg['lowc']] or [np.zeros(ns,bool)],axis=0)],
                            np.ones(int((use & ~np.any([(s>=a)&(s<=b) for a,b in cfg['lowc']] or [np.zeros(ns,bool)],axis=0)).sum())),0.15)
    up=up0.copy()
    Lf=ndi.gaussian_filter(SL,(4.0,1.2)); gLf=np.clip(np.gradient(Lf,dn,axis=1),0,None)
    for a,b in cfg['lowc']:
        idx=np.nonzero((s>=a)&(s<=b))[0]; pred=spl0(s[idx]); cost=-gLf[idx].copy()
        for k in range(len(idx)): cost[k,np.abs(offs-pred[k])>3.0]=1e3
        p=dp_path(cost,max_step=1,pen=0.3); up[idx]=offs[p]; wt[idx]=0.4
    for sa,oa in cfg.get('anchors',[]):
        ia=int(sa*2); up[ia-6:ia+7]=oa; use[ia-6:ia+7]=True; wt[ia-6:ia+7]=0.3; anchor[ia-6:ia+7]=True
    # robust smoothing spline (s parameter ~ (0.35 px)^2 per point); gaps are bridged by the spline
    spl,sig=robust_smooth(s[use],up[use],wt[use],0.12)
    up_s=spl(s)
    # ---- final smooth upper edge: robust cubic LSQ spline y(x) in a chord-aligned IMAGE frame with explicit stiffness
    #      (knots every ~55 px, none inside a no-data stretch), so that the seed line's own wiggles cannot leak in
    Uraw=c+up[:,None]*n
    iu=np.nonzero(use)[0]; Pa=Uraw[iu[0]]; eh=Uraw[iu[-1]]-Pa; eh/=np.linalg.norm(eh); nh=np.array([-eh[1],eh[0]])
    X=(Uraw-Pa)@eh; Y=(Uraw-Pa)@nh
    xk=X[iu]; yk=Y[iu]; wk=wt[iu].copy()
    kn=list(np.arange(xk.min()+55,xk.max()-30,55))
    if not cfg.get('anchors'):
        for a,b in cfg['nodata']:
            xa=np.interp(a,s,X); xb=np.interp(b,s,X); lo,hi=min(xa,xb)-8,max(xa,xb)+8
            kn=[k_ for k_ in kn if not (lo<k_<hi)]
    w_=wk.copy()
    for it in range(12):
        ls=LSQUnivariateSpline(xk,yk,kn,w=w_,k=3); rr=yk-ls(xk)
        sig=max(1.4826*np.median(np.abs(rr-np.median(rr))),0.1); w_=wk/np.sqrt(np.maximum(1.0,(np.abs(rr)/(1.5*sig))**2))
    dls0=ls.derivative(1); d2ls=ls.derivative(2)
    # continuation beyond the last data point (free end): value and slope continuous, curvature = mean curvature of the
    # fitted spline over its last 60 px (the unconstrained end of the last cubic piece is not trusted)
    xe=float(xk.max()); ye=float(ls(xe)); se=float(dls0(xe)); ke=float(np.mean(d2ls(np.linspace(xe-60,xe,61))))
    ls_raw=ls
    ls=lambda x: np.where(np.asarray(x)<=xe, ls_raw(np.minimum(x,xe)), ye+se*(np.asarray(x)-xe)+0.5*ke*(np.asarray(x)-xe)**2)
    dls=lambda x: np.where(np.asarray(x)<=xe, dls0(np.minimum(x,xe)), se+ke*(np.asarray(x)-xe))
    # express the fitted curve as an offset along each seed normal (Newton on the intersection)
    o=up_s.copy()
    for it in range(6):
        Pp=c+o[:,None]*n; xp=(Pp-Pa)@eh; yp=(Pp-Pa)@nh
        f=ls(xp)-yp; den=(n@nh)-dls(xp)*(n@eh); o=o+f/den
    inside=(s>=s[iu[0]]); up_s=np.where(inside,o,up_s)   # beyond fit_end: smooth continuation, see above (<= 12 px)
    print(f'   chord-frame LSQ spline: {len(kn)} interior knots, robust sigma {sig:.2f} px, rms resid (w=1) {np.sqrt(np.mean(rr[wk>0.9]**2)):.2f} px, max |resid| smoothed(10px) {np.abs(ndi.uniform_filter1d(rr,20)).max():.2f}')
    # beyond fit_end: quadratic extrapolation of the fitted edge (last 60 px) up to the free end
    fe=cfg['fit_end']; m=(s>=fe-60)&(s<=fe); pc=np.polyfit(s[m]-fe,up_s[m],2); pass   # (continuation beyond fit_end is handled by the chord-frame spline above)
    # before the first fully visible station: linear extrapolation (only used for display of the partly hidden stretch)
    m=(s>=v0)&(s<=v0+30); pc1=np.polyfit(s[m]-v0,up_s[m],1); ex=s<v0; up_s[ex]=np.polyval(pc1,s[ex]-v0)
    # ---- body thickness: bracket between the bright-body end B (inner bound: half-ish level of L, cut short by ink)
    #      and the fuzz-opened end of all neutral material Cop (outer bound: includes the base of the burr)
    Cop=np.full(ns,np.nan); 
    for a,b in cfg['chroma_bg']+cfg['inked_bg']:
        m=np.nonzero((s>=a)&(s<=b))[0]; y=Cb[m]; y=np.where(np.isfinite(y),y,np.nanmedian(y)); Cop[m]=ndi.grey_opening(y,size=16)
    Bop=np.full(ns,np.nan)
    for a,b in cfg['chroma_bg']:
        m=np.nonzero((s>=a)&(s<=b))[0]; y=B[m]; y=np.where(np.isfinite(y),y,np.nanmedian(y)); Bop[m]=ndi.median_filter(y,size=16,mode='nearest')
    clean=np.zeros(ns,bool)
    for a,b in cfg['chroma_bg']: clean|=(s>=a)&(s<=b)
    t_in=(Bop-up_s)[clean]; t_out=(Cop-up_s)[clean]; sc=s[clean]
    t_mid=0.5*(t_in+t_out)
    # linear model t(s) by robust (Huber-ish IRLS) regression
    A=np.c_[np.ones(len(sc)),sc-sc.mean()]; w=np.ones(len(sc))
    for it in range(10):
        co=np.linalg.lstsq(A*w[:,None],t_mid*w,rcond=None)[0]; r=t_mid-A@co
        sg=max(1.4826*np.median(np.abs(r)),0.2); w=1/np.sqrt(np.maximum(1,(np.abs(r)/(1.5*sg))**2))
    t_const=float(np.median(t_mid)); slope=float(co[1])
    # slope significance: bootstrap over 20-px blocks
    blocks=np.floor(sc/20).astype(int); ub=np.unique(blocks); rng=np.random.default_rng(0); sl=[]
    for k in range(300):
        pick=rng.choice(ub,len(ub)); ii=np.concatenate([np.nonzero(blocks==b_)[0] for b_ in pick])
        A2=np.c_[np.ones(len(ii)),sc[ii]-sc.mean()]; sl.append(np.linalg.lstsq(A2,t_mid[ii],rcond=None)[0][1])
    slope_sd=float(np.std(sl))
    print(f'{name}: upper sigma {sig:.2f}px | body t: inner {np.median(t_in):.1f} outer {np.median(t_out):.1f} mid {t_const:.1f} px; slope {slope*100:.2f}+-{slope_sd*100:.2f} px/100px; resid sd {np.std(r):.2f}')
    use_lin = abs(slope)>2*slope_sd and abs(slope)*(v1-v0)>1.5
    t_model = (co[0]+slope*(s-sc.mean())) if use_lin else np.full(ns,t_const)
    inked=np.zeros(ns,bool)
    for a,b in cfg['inked_bg']: inked|=(s>=a)&(s<=b)
    print('   linear model used:',use_lin,' t at ends:',round(float(t_model[int(v0*2)]),1),round(float(t_model[int(v1*2)]),1),
          '| inked stretch outer width median',round(float(np.nanmedian((Cop-up_s)[inked])),1) if inked.any() else None)
    # ---- curves in image space. upper curve U(s); its own normal (pointing to the burr side, +offset)
    U=c+up_s[:,None]*n
    tU,nU=tangents_normals(U,sm=10)
    if np.sum(nU*n)<0: nU=-nU
    Cn=U+0.5*t_model[:,None]*nU; Lw=U+t_model[:,None]*nU
    np.savez(O+f'p{name}_trace.npz',s=s,U=U,C=Cn,Lw=Lw,nU=nU,t_model=t_model,up=up,up_s=up_s,Bop=Bop,Cop=Cop,B=B,Cb=Cb,
             sig_up=sig,t_in=np.median(t_in),t_out=np.median(t_out),t_mid=t_const,slope=slope,slope_sd=slope_sd,use_lin=use_lin,
             vis=np.array(cfg['vis']),vanish=cfg['vanish'],fit_end=cfg['fit_end'],used=use,wt=wt,anchor=anchor, seed_c=c, seed_n=n)
    # straightened check picture (6 px/px)
    bgr=cv2.imread(P+name+'.png')
    Simg,_=straighten(bgr.astype(np.float32),c,n,half=40,dn=0.25)
    S8=cv2.resize(np.clip(Simg,0,255).astype(np.uint8),None,fx=1,fy=2,interpolation=cv2.INTER_LINEAR)
    T=np.ascontiguousarray(np.transpose(S8,(1,0,2))); T=cv2.resize(T,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_LINEAR)
    def dr(arr,col,m=None,th=1):
        ok=np.isfinite(arr) if m is None else (np.isfinite(arr)&m)
        idx=np.nonzero(ok)[0]; br=np.nonzero(np.diff(idx)>1)[0]+1
        for seg in np.split(idx,br):
            if len(seg)<2: continue
            cv2.polylines(T,[np.c_[(seg*0.5*6),((arr[seg]+40)*6)].astype(np.int32).reshape(-1,1,2)],False,col,th,cv2.LINE_AA)
    vis=(s>=v0)&(s<=v1)
    # project image-space curves back to seed offsets for display (approx: offset along seed normal)
    dr(up,(0,200,255),use); dr(up_s,(0,0,255),vis); dr(Cop,(255,0,255)); dr(Bop,(255,128,0))
    offC=np.sum((Cn-c)*n,1); offL=np.sum((Lw-c)*n,1)
    dr(offC,(0,255,0),vis); dr(offL,(255,0,0),vis)
    for st in range(0,int(ns*0.5),20):
        cv2.putText(T,str(st),(st*6+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1); cv2.line(T,(st*6,0),(st*6,6),(0,0,255),1)
    w_=T.shape[1]//3
    for k in range(3): cv2.imwrite(O+f'p{name}_trace_{k}.png',T[:,max(0,k*w_-30):(k+1)*w_+30])
for nm in ['10','11']: run(nm)

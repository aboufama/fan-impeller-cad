"""Pass 1: boundary candidates around hand anchors in the seed-curve frame -> robust splines -> smooth centre curve (reference for pass 2)."""
import sys, numpy as np, cv2
from p07_p08_lib import *
from p07_p08_detect1 import overlay_chunks
# anchors in the seed frame: (s, offset) for the upper corner of the sawn face; cue switch position; valid s range
# srange = body range used for the fits (finger-side limit = last fully visible point, free-end limit = start of the end blob)
CFG={'07':dict(srange=(8,408), sil_until=168, dipA=[(168,-10.5),(180,-12),(240,-13.5),(270,-11.5),(300,-12),(330,-9.5),(360,-10.5),(390,-10.5),(408,-10.5)], tip_s=433),
     '08':dict(srange=(30,522), sil_until=200, dipA=[(200,-12.5),(250,-12.5),(290,-11),(330,-11),(370,-11),(410,-11),(450,-9.5),(490,-7),(522,-7)], tip_s=546)}
def detect(name, c, s, n, U_anchor, half_win_u=2.5, sil=None, thrW=50.0, lo_guess=None):
    im,L,C,a,b=load(name)
    half=40; dn=0.25
    Ls,offs=straighten(L,c,n,half,dn); Cs,_=straighten(C,c,n,half,dn)
    Lf=gaussian_filter(Ls,(2.0,1.0)); Cf=gaussian_filter(Cs,(2.0,1.0)); W=Lf-Cf
    La=gaussian_filter(Ls,(5.0,1.2))                      # 2.5 px along s, 0.3 px across: for the thin dark corner line
    N=len(s); up=np.full(N,np.nan); lo=np.full(N,np.nan); cue=np.zeros(N,int)
    for i in range(N):
        ua=U_anchor[i]
        if not np.isfinite(ua): continue
        if sil[i]:
            # silhouette: W half-level crossing nearest to the anchor (search +-4 px), scanning upward from 3 px inside
            j=int(round((ua+3.5+half)/dn)); j=min(max(j,1),len(offs)-2)
            jj=j
            while jj>0 and W[i,jj]>thrW and offs[jj]>ua-5: jj-=1
            if W[i,jj]<=thrW<W[i,jj+1]:
                up[i]=offs[jj]+(thrW-W[i,jj])/(W[i,jj+1]-W[i,jj])*dn; cue[i]=1
        else:
            m=(offs>=ua-half_win_u)&(offs<=ua+half_win_u); idx=np.nonzero(m)[0]
            k=idx[np.argmin(La[i,idx])]
            if idx[0]<k<idx[-1]:
                # parabolic sub-sample minimum
                y0,y1,y2=La[i,k-1],La[i,k],La[i,k+1]; d=0.5*(y0-y2)/(y0-2*y1+y2+1e-9)
                depth=min(La[i,max(k-12,0):k].max(),La[i,k+1:k+13].max())-y1
                if depth>0.8: up[i]=offs[k]+d*dn; cue[i]=2
        # lower boundary: first W crossing below thrW scanning downward from 4 px below the upper anchor
        j=int(round((ua+5+half)/dn)); jj=j
        lim = ua+26
        while jj<len(offs)-1 and W[i,jj]>thrW and offs[jj]<lim: jj+=1
        if W[i,jj]<=thrW and W[i,jj-1]>thrW and jj>j:
            lo[i]=offs[jj]-(thrW-W[i,jj])/(W[i,jj-1]-W[i,jj])*dn
    return up,lo,cue,offs
def run(name):
    cfg=CFG[name]
    c,s=seed_curve(name,0.5,ext=(25,25)); t,n=tangents_normals(c)
    # anchor function
    A=np.full(len(s),np.nan); sil=s<cfg['sil_until']
    d=np.array(cfg['dipA'])
    A[~sil]=np.interp(s[~sil],d[:,0],d[:,1])
    # for silhouette columns the anchor comes from the pass-0 W crossing (median-filtered)
    det=np.load(O+f'p{name}_det1.npz'); u0=det['up_w']
    from scipy.ndimage import median_filter
    u0f=np.where(np.isfinite(u0),u0,np.nanmedian(u0[sil])); u0f=median_filter(u0f,31)
    A[sil]=u0f[sil]
    ok=(s>=cfg['srange'][0])&(s<=cfg['srange'][1]); A[~ok]=np.nan
    up,lo,cue,offs=detect(name,c,s,n,A,sil=sil)
    np.savez(O+f'p{name}_pass1.npz',c=c,s=s,n=n,t=t,up=up,lo=lo,cue=cue,A=A)
    fu=np.isfinite(up); fl=np.isfinite(lo)
    print(name,'upper found',fu.sum(),'of',ok.sum(),' sil',(cue==1).sum(),' dip',(cue==2).sum(),' lower',fl.sum())
    # robust splines (knots every ~45 px)
    s0,s1=cfg['srange']
    kn=np.arange(s0+45,s1-30,45.0)
    su,sigu=robust_lsq_spline(s[fu],up[fu],kn[(kn>s[fu][0]+5)&(kn<s[fu][-1]-5)],huber=1.5)
    sl,sigl=robust_lsq_spline(s[fl],lo[fl],kn[(kn>s[fl][0]+5)&(kn<s[fl][-1]-5)],huber=1.2,asym=(0.5,1.0))
    Uf=np.where(ok,su(s),np.nan); Lf=np.where(ok,sl(s),np.nan)
    print('  sig upper %.2f lower %.2f ; thickness med %.2f (p10 %.2f p90 %.2f)'%(sigu,sigl,np.nanmedian(Lf-Uf),np.nanpercentile(Lf-Uf,10),np.nanpercentile(Lf-Uf,90)))
    np.savez(O+f'p{name}_pass1.npz',c=c,s=s,n=n,t=t,up=up,lo=lo,cue=cue,A=A,Uf=Uf,Lf=Lf)
    fn=overlay_chunks(name,c,n,s,[(up,(0,255,0)),(lo,(255,0,255)),(Uf,(0,128,0)),(Lf,(160,0,160)),((Uf+Lf)/2,(0,200,255))],'pass1')
    print(fn)
if __name__=='__main__':
    for nm in sys.argv[1:]: run(nm)

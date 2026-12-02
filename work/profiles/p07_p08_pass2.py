"""Pass 2: joint robust fit  upper U(s) = cubic B-spline,  lower = U(s) + T(s) with T quadratic (smooth blade thickness),
from: silhouette / dark-corner-line candidates (upper) and ink-skipping whiteness crossings (lower)."""
import sys, numpy as np, cv2
from scipy.interpolate import BSpline
from p07_p08_lib import *
from p07_p08_detect1 import overlay_chunks
from p07_p08_pass1 import CFG
ZONE={'07':dict(tfit=(12,404)), '08':dict(tfit=(34,518))}
def lower_candidates(name, c, s, n, Uguess, zone_split, thrW=50.0):
    im,L,C,a,b=load(name); half=40; dn=0.25
    Ls,offs=straighten(L,c,n,half,dn); Cs,_=straighten(C,c,n,half,dn)
    Lf=gaussian_filter(Ls,(2.0,1.0)); Cf=gaussian_filter(Cs,(2.0,1.0)); W=Lf-Cf
    N=len(s); loW=np.full(N,np.nan); loC=np.full(N,np.nan)
    look=int(4/dn)
    for i in range(N):
        ua=Uguess[i]
        if not np.isfinite(ua): continue
        j=int(round((ua+5+half)/dn)); jj=j; lim=int(round((ua+26+half)/dn)); lim=min(lim,len(offs)-2)
        while jj<lim:
            if W[i,jj]<=thrW:
                # ink speck inside the face?  whiteness recovers (>thr+12) within 4 px below -> keep scanning
                seg=W[i,jj:jj+look]
                if seg.max()>thrW+12 and Cf[i,jj:jj+look].max()<16:
                    jj=jj+int(np.argmax(seg>thrW+12)); continue
                loW[i]=offs[jj]-(thrW-W[i,jj])/(W[i,jj-1]-W[i,jj]+1e-9)*dn; break
            jj+=1
        # chroma crossing (tan / skin background below): first C>25 going down
        jj=j
        while jj<lim and Cf[i,jj]<25: jj+=1
        if jj<lim: loC[i]=offs[jj]-(Cf[i,jj]-25)/(Cf[i,jj]-Cf[i,jj-1]+1e-9)*dn
    return loW,loC
def bspline_basis(x, knots_int, x0, x1, k=3):
    t=np.r_[[x0]*(k+1),knots_int,[x1]*(k+1)]; nb=len(t)-k-1
    B=np.zeros((len(x),nb))
    for j in range(nb):
        cj=np.zeros(nb); cj[j]=1; B[:,j]=BSpline(t,cj,k,extrapolate=True)(x)
    return B,t
def joint_fit(s, up, cue, lo, lo_kind, srange, tfit, knot_step=45.0, iters=15, torder=1):
    s0,s1=srange
    kn=np.arange(s0+knot_step,s1-knot_step*0.6,knot_step)
    sm=(s0+s1)/2; sc=(s1-s0)/2
    def P(x): 
        z=(x-sm)/sc; return np.vstack([z**k for k in range(torder+1)]).T
    iu=np.nonzero(np.isfinite(up))[0]; il=np.nonzero(np.isfinite(lo)&(s>=tfit[0])&(s<=tfit[1]))[0]
    Bu,t=bspline_basis(s[iu],kn,s0,s1); Bl,_=bspline_basis(s[il],kn,s0,s1)
    nb=Bu.shape[1]; npar=nb+torder+1
    A=np.zeros((len(iu)+len(il),npar)); y=np.r_[up[iu],lo[il]]
    A[:len(iu),:nb]=Bu; A[len(iu):,:nb]=Bl; A[len(iu):,nb:]=P(s[il])
    sig0=np.r_[np.where(cue[iu]==1,0.25,0.8), np.where(lo_kind[il]==1,2.5,2.5)]
    isl=np.r_[np.zeros(len(iu),bool),np.ones(len(il),bool)]
    w=1/sig0
    for it in range(iters):
        x,*_=np.linalg.lstsq(A*w[:,None],y*w,rcond=None)
        r=(y-A@x)/sig0
        ww=1/np.sqrt(np.maximum(1.0,(np.abs(r)/1.5)**2))
        # lower candidates lying OUTSIDE the model (positive residual = burr / fuzz) get less weight than inside ones
        w=ww/sig0
    r=y-A@x
    Bfull,_=bspline_basis(np.clip(s,s0,s1),kn,s0,s1)
    U=Bfull@x[:nb]; T=P(np.clip(s,tfit[0],tfit[1]))@x[nb:]
    ok=(s>=s0)&(s<=s1); U[~ok]=np.nan; T[~ok]=np.nan
    stats=dict(rms_upper_sil=float(np.sqrt(np.mean(r[:len(iu)][cue[iu]==1]**2))) if (cue[iu]==1).any() else None,
               mad_upper_dip=float(1.4826*np.median(np.abs(r[:len(iu)][cue[iu]==2]))) if (cue[iu]==2).any() else None,
               mad_lower=float(1.4826*np.median(np.abs(r[len(iu):]))), tcoef=[float(v) for v in x[nb:]], sm=float(sm), sc=float(sc))
    return U,T,stats
def run(name, tag='pass2'):
    cfg=CFG[name]; zn=ZONE[name]
    d=np.load(O+f'p{name}_pass1.npz'); c=d['c']; s=d['s']; n=d['n']; up=d['up']; cue=d['cue']; Uf=d['Uf']
    loW,loC=lower_candidates(name,c,s,n,Uf,None)
    lo=loW.copy(); kind=np.ones(len(s),int)      # lower edge of the solid white face = first non-white crossing (ink specks skipped); loC (silhouette incl. burr) kept for reference
    U,T,st=joint_fit(s,up,cue,lo,kind,cfg['srange'],zn['tfit'])
    print(name,st); print('  T at ends/mid:',np.round([np.nanmin(T),np.nanmedian(T),np.nanmax(T)],2))
    np.savez(O+f'p{name}_{tag}.npz',c=c,s=s,n=n,up=up,cue=cue,lo=lo,loW=loW,loC=loC,U=U,T=T)
    fn=overlay_chunks(name,c,n,s,[(up,(0,255,0)),(loW,(255,0,255)),(loC,(255,128,0)),(U,(0,128,0)),(U+T,(160,0,160)),(U+T/2,(0,200,255))],tag)
    print(fn)
if __name__=='__main__':
    for nm in sys.argv[1:]: run(nm)

# joint reassembly in parallax-corrected plan coordinates (photo 02 geometry, heights from the 02/05 stereo)
import numpy as np, sys
from scipy.optimize import least_squares
from data import *
from plan import Plan
from register import Curve, trim
def rot(th): return np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
class Problem:
    def __init__(s,lam,mirror=False,use_heights=True):
        s.P=Plan(lam,use_heights); G=s.P.G; s.G=G; s.mirror=mirror
        s.mould=s.P.on('loose',G['mould']); s.root=s.P.on('loose',G['root']); s.curve=Curve(s.mould)
        s.blade=s.P.on('loose',G['loose']); _,s.cb=poly_area_centroid(s.blade)
        s.cs=s.P.on('union',G['union']).mean(0)
        s.ends={}; s.cuts={}
        for k,d in G['strips'].items():
            e=[trim(resample(s.pre_on(d['arc']),1.0),5)] if k==1 else [trim(resample(s.pre_on(d['end_left']),1.0),3),trim(resample(s.pre_on(d['end_right']),1.0),3)]
            s.ends[k]=e
            if k<7:
                c=trim(resample(s.pre_cut(d['root_c']),2.0),6)
                t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; n=np.c_[-t[:,1],t[:,0]]
                if n[:,1].mean()<0: n=-n
                s.cuts[k]=(c,n)
        s.c0={k:np.vstack(e).mean(0) for k,e in s.ends.items()}
    def _m(s,q):
        q=q-s.cs
        return q*[-1,1] if s.mirror else q
    def pre_on(s,p_px): return s._m(s.P.on('union',p_px))
    def pre_cut(s,p_px): return s._m(s.P.cut(p_px))
    def place(s,par,k,q):
        sx=np.exp(par[3]); th,x,y=par[5+3*(k-1):8+3*(k-1)]
        c=s.c0[k]*[sx,1]
        q=(q*[sx,1]-c)@rot(th).T+c+[x,y]
        return q@rot(par[0]).T+s.cb+par[1:3]
    def resid(s,par,w_cut=2.0,parts=False):
        r_end=[];r_cut=[]
        for k in s.ends:
            for e in s.ends[k]:
                d,_=s.curve.sd(s.place(par,k,e)); r_end.append(d)
        for k,(c,n) in s.cuts.items():
            a=s.place(par,k,c); b=s.place(par,k+1,c); nn=n@rot(par[0]+par[5+3*(k-1)]).T
            r_cut.append((((b-a)*nn).sum(1)-par[26])*w_cut)
        if parts: return r_end,r_cut
        return np.concatenate(r_end+r_cut)
    def solve(s,free_sx=False,delta=None,g_starts=(-12,-6,0,6,12)):
        best=None
        for g0 in np.radians(g_starts):
            for gy in [-8,0,8]:
                p=np.zeros(27); p[0]=g0; p[2]=gy
                if delta is not None: p[26]=delta
                def f1(x):
                    q=p.copy(); q[:3]=x; return np.concatenate(s.resid(q,parts=True)[0])
                r1=least_squares(f1,p[:3],loss='soft_l1',f_scale=3.0); p[:3]=r1.x
                free=list(range(5,26))+([3] if free_sx else [])+([26] if delta is None else [])
                def f2(x):
                    q=p.copy(); q[free]=x; return s.resid(q)
                xs=[(0.01 if (i==3 or (5<=i<26 and (i-5)%3==0)) else 1.0) for i in free]
                r2=least_squares(f2,p[free],loss='soft_l1',f_scale=1.5,x_scale=xs)
                q=p.copy(); q[free]=r2.x
                if best is None or r2.cost<best[0]: best=(r2.cost,q,r2,free)
        s.par=best[1]; s.cost=best[0]; free=best[3]
        re,rc=s.resid(s.par,parts=True); end_rms={}; i=0
        for k in s.ends:
            v=np.concatenate(re[i:i+len(s.ends[k])]); i+=len(s.ends[k]); end_rms[k]=float(np.sqrt((v**2).mean()))
        re=np.concatenate(re); rc=np.concatenate(rc)/2.0
        J=best[2].jac
        try:
            cov=np.linalg.inv(J.T@J)*2*best[0]/max(len(best[2].fun)-len(free),1); sig={f:float(np.sqrt(cov[i,i])) for i,f in enumerate(free) if f in (3,26)}
        except Exception: sig={}
        s.stats=dict(cost=float(best[0]),rms_end=float(np.sqrt((re**2).mean())),rms_cut=float(np.sqrt((rc**2).mean())),sx=float(np.exp(s.par[3])),delta=float(s.par[26]),sig=sig,
                     rot_deg=[float(np.degrees(s.par[5+3*i])) for i in range(7)],end_rms=end_rms)
        return s.stats
    def map_on(s,k,p_px): return s.place(s.par,k,s.pre_on(p_px))
    def map_cut(s,k,p_px): return s.place(s.par,k,s.pre_cut(p_px))
if __name__=='__main__':
    for lam in [0.0,0.5,1.0]:
        for uh in [True,False]:
            for mirror in [False,True]:
                P=Problem(lam,mirror,uh)
                for kw in [dict(),dict(free_sx=True)]:
                    st=P.solve(**kw)
                    print('lam %.1f heights %d mirror %d'%(lam,uh,mirror),'sx free' if kw else 'sx=1   ','cost %.1f rms_end %.2f rms_cut %.2f sx %.4f delta %.2f'%(st['cost'],st['rms_end'],st['rms_cut'],st['sx'],st['delta']),'sig',{k:round(v,4) for k,v in st['sig'].items()},'end rms/strip',' '.join('%.1f'%st['end_rms'][k] for k in range(1,8)))
                sys.stdout.flush()

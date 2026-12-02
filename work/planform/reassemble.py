# joint reassembly of the 7 strips on the loose-blade outline (rectified bench frame of one photo)
import numpy as np, sys
from scipy.optimize import least_squares
from data import *
from strips_geom import strip_sides
from register import rectifiers, Curve, trim
def rot(th): return np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
class Problem:
    def __init__(s,variant,ph,mirror=False,M=None):
        s.variant=variant; s.ph=ph; s.mirror=mirror
        s.M=rectifiers(variant)[ph] if M is None else M
        s.L=load_loose(ph); s.S,s.raw=strip_sides(ph)
        s.mould=hom(s.M,s.L['moulded']); s.curve=Curve(s.mould)
        s.blade=resample(hom(s.M,s.L['contour']),0.5,closed=True)
        _,s.cb=poly_area_centroid(s.blade)
        s.cs=np.vstack([hom(s.M,d['contour']) for d in s.S.values()]).mean(0)
        s.ends={}; s.cuts={}
        for k,d in s.S.items():
            e=[trim(resample(s.pre(d['arc']),1.0),4)] if k==1 else [trim(resample(s.pre(d['end_left']),1.0)),trim(resample(s.pre(d['end_right']),1.0))]
            s.ends[k]=e
            if k<7:
                c=trim(resample(s.pre(d['root_c']),2.0),6)
                t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; s.cuts[k]=(c,np.c_[-t[:,1],t[:,0]])
        s.c0={k:np.vstack(e).mean(0) for k,e in s.ends.items()}
    def pre(s,p_px):
        q=hom(s.M,p_px)-s.cs
        if s.mirror: q=q*[-1,1]
        return q            # strip-layout frame centred on the strip-set centroid
    def place(s,par,k,q):
        """par: [g_th,g_x,g_y, lsx,lsy, (th,x,y)*7, delta*6]"""
        sx,sy=np.exp(par[3]),np.exp(par[4]); th,x,y=par[5+3*(k-1):8+3*(k-1)]
        c=s.c0[k]*[sx,sy]
        q=(q*[sx,sy]-c)@rot(th).T+c+[x,y]
        return q@rot(par[0]).T+s.cb+par[1:3]
    def resid(s,par,w_cut=1.0,parts=False):
        r_end=[];r_cut=[]
        for k in s.ends:
            for e in s.ends[k]:
                d,_=s.curve.sd(s.place(par,k,e)); r_end.append(d)
        for k,(c,n) in s.cuts.items():
            a=s.place(par,k,c); b=s.place(par,k+1,c)
            # normal in placed frame of strip k
            th=par[0]+par[5+3*(k-1)]; nn=(n*[1/np.exp(par[3]),1/np.exp(par[4])]); nn/=np.linalg.norm(nn,axis=1)[:,None]; nn=nn@rot(th).T
            r_cut.append((((b-a)*nn).sum(1)-par[26+k-1])*w_cut)
        if parts: return r_end,r_cut
        return np.concatenate(r_end+r_cut)
    def solve(s,free_sx=False,free_sy=False,shared_delta=False,delta_fixed=None,verbose=False):
        best=None
        for g0 in np.radians([-12,-6,0,6,12]):
            for gy in [-10,0,10]:
                p=np.zeros(32); p[0]=g0; p[2]=gy
                # stage 1: global rigid only
                def f1(x):
                    q=p.copy(); q[:3]=x; return np.concatenate(s.resid(q,parts=True)[0])
                r1=least_squares(f1,p[:3],loss='soft_l1',f_scale=3.0)
                p[:3]=r1.x
                free=list(range(0,3))+list(range(5,26))
                if free_sx: free.append(3)
                if free_sy: free.append(4)
                if delta_fixed is None:
                    free+= [26] if shared_delta else list(range(26,32))
                else: p[26:32]=delta_fixed
                # remove gauge: global rigid duplicates per-strip rigid -> fix global after stage 1
                free=[i for i in free if i>2]
                def f2(x):
                    q=p.copy(); q[free]=x
                    if shared_delta and delta_fixed is None: q[26:32]=q[26]
                    return s.resid(q)
                r2=least_squares(f2,p[free],loss='soft_l1',f_scale=2.0,x_scale=[ (0.01 if (i in (3,4) or (i>=5 and i<26 and (i-5)%3==0)) else 1.0) for i in free])
                q=p.copy(); q[free]=r2.x
                if shared_delta and delta_fixed is None: q[26:32]=q[26]
                cost=r2.cost
                if best is None or cost<best[0]: best=(cost,q,r2)
        s.par=best[1]; s.cost=best[0]
        re,rc=s.resid(s.par,parts=True); re=np.concatenate(re); rc=np.concatenate(rc)
        s.stats=dict(cost=best[0],rms_end=float(np.sqrt((re**2).mean())),rms_cut=float(np.sqrt((rc**2).mean())),sx=float(np.exp(s.par[3])),sy=float(np.exp(s.par[4])),delta=s.par[26:32].tolist())
        return s.stats
    def map_px(s,k,p_px): return s.place(s.par,k,s.pre(p_px))
if __name__=='__main__':
    for variant in ['A','B1']:
        for ph in ['02','05']:
            for mirror in [False,True]:
                P=Problem(variant,ph,mirror)
                for kw in [dict(),dict(free_sx=True),dict(free_sx=True,free_sy=True,delta_fixed=np.zeros(6))]:
                    st=P.solve(**kw)
                    print(variant,ph,'mirror',int(mirror),kw if kw else 'rigid','cost %.1f rms_end %.2f rms_cut %.2f sx %.4f sy %.4f'%(st['cost'],st['rms_end'],st['rms_cut'],st['sx'],st['sy']),'delta',np.round(st['delta'],2))
                sys.stdout.flush()

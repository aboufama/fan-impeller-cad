# register every strip (its moulded end segments) rigidly onto the loose-blade moulded outline, in the rectified bench frame
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
from data import *
from strips_geom import strip_sides
from rect import normalise
z=np.load('rect.npz'); H=z['H']; Hi=np.linalg.inv(H)
def rectifiers(variant):
    M2=normalise({'A':z['MA'],'B1':z['MH2'],'B2':z['MH5']@H}[variant]); return {'02':M2,'05':M2@Hi}
class Curve:
    def __init__(s,p,step=0.1):
        s.p=resample(p,step); s.tree=cKDTree(s.p)
        t=np.gradient(s.p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; s.n=np.c_[t[:,1],-t[:,0]]
    def sd(s,q):
        d,i=s.tree.query(q); return ((q-s.p[i])*s.n[i]).sum(1), i
def T(par,p,c0,mirror=False):
    th,tx,ty=par[:3]; s=np.exp(par[3]) if len(par)>3 else 1.0
    q=p-c0
    if mirror: q=q*[-1,1]
    R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]])
    return s*q@R.T+c0+[tx,ty]
def trim(p,t=2.5):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; m=(s>t)&(s<s[-1]-t); return p[m]
def register_strip(ends,curve,c0,mirror=False,scale=1.0,y_starts=np.arange(-40,41,8),th_starts=(0,),free_scale=False):
    pts=np.vstack(ends); best=None
    for y0 in y_starts:
        for th0 in th_starts:
            x0=[th0,0,y0]+([np.log(scale)] if free_scale else [])
            def f(par):
                q=T(par if free_scale else list(par)+[np.log(scale)],pts,c0,mirror); d,_=curve.sd(q); return d
            r=least_squares(f,x0,loss='soft_l1',f_scale=1.0,x_scale=[0.02,1,1]+([0.01] if free_scale else []))
            d=f(r.x); cost=np.sqrt((d**2).mean())
            if best is None or cost<best[0]: best=(cost,r.x if free_scale else np.r_[r.x,np.log(scale)],d)
    return best
def run(variant,ph,mirror=False,scale=1.0,free_scale=False,verbose=False):
    M=rectifiers(variant)[ph]; L=load_loose(ph); S,raw=strip_sides(ph)
    mould=hom(M,L['moulded']); curve=Curve(mould)
    A_,cb=poly_area_centroid(resample(hom(M,L['contour']),0.5,closed=True))
    # strip-set centroid
    allp=np.vstack([hom(M,d['contour']) for d in S.values()]); cs=allp.mean(0)
    out={}
    for k,d in S.items():
        ends=[trim(hom(M,d['arc']),4)] if k==1 else [trim(hom(M,d['end_left'])),trim(hom(M,d['end_right']))]
        # pre-shift: bring the strip set onto the blade
        ends0=[e-cs+cb for e in ends] if not mirror else [(e-cs)*[-1,1]+cb for e in ends]
        c0=np.vstack(ends0).mean(0)
        cost,par,dres=register_strip(ends0,curve,c0,False,scale,free_scale=free_scale)
        out[k]=dict(cost=cost,par=par,c0=c0,shift=cb-cs,mirror=mirror,n=len(dres))
        if verbose: print(f'  {variant} {ph} mirror={mirror} strip {k}: rms {cost:.2f}  th {np.degrees(par[0]):.2f} t ({par[1]:.1f},{par[2]:.1f}) s {np.exp(par[3]):.4f}')
    return out,dict(M=M,L=L,S=S,curve=curve,cb=cb,cs=cs)
def apply(o,geo,k,p_px,):
    """map px points of strip k (photo of geo) into the loose-blade bench frame using the registration o[k]"""
    q=hom(geo['M'],p_px); q=(q-geo['cs'])*([-1,1] if o[k]['mirror'] else [1,1])+geo['cb']
    return T(o[k]['par'],q,o[k]['c0'],False)
if __name__=='__main__':
    for variant in ['A','B1']:
        for ph in ['02','05']:
            for mirror in [False,True]:
                o,geo=run(variant,ph,mirror)
                tot=np.sqrt(np.sum([v['cost']**2*v['n'] for v in o.values()])/np.sum([v['n'] for v in o.values()]))
                print(variant,ph,'mirror',mirror,'total rms %.2f'%tot,' per strip',' '.join('%.2f'%o[k]['cost'] for k in sorted(o)))
    print('--- global scale scan (not mirrored vs mirrored) ---')
    for variant in ['A','B1']:
        for ph in ['02','05']:
            for mirror in [False,True]:
                row=[]
                for s in [0.94,0.96,0.98,1.0,1.02,1.04,1.06]:
                    o,geo=run(variant,ph,mirror,scale=s)
                    row.append(np.sqrt(np.sum([v['cost']**2*v['n'] for v in o.values()])/np.sum([v['n'] for v in o.values()])))
                print(variant,ph,'mirror',mirror,' rms vs scale 0.94..1.06:',' '.join('%.2f'%r for r in row))

import cv2, numpy as np, json
from scipy.optimize import least_squares
from lib import *
from hub1 import fit_ring, ring_points, L
from hub2 import view
im=load()
t=np.load('tmp_DE.npy',allow_pickle=True).item()
D,E,pD,pE=t['D'],t['E'],t['pD'],t['pE']
TH=0.5*(D['theta_deg']+E['theta_deg']); RHO=0.5*(D['b']/D['a']+E['b']/E['a'])
print('theta',TH,'rho',RHO,'tilt',np.rad2deg(np.arccos(RHO)))
def fit_con(p,guess,th=TH,rho=RHO,trim=2.5):
    p=np.asarray(p,float)
    def mk(x): return dict(cx=x[0],cy=x[1],a=x[2],b=x[2]*rho,theta_deg=th)
    x=np.array([guess['cx'],guess['cy'],guess['a']],float)
    for _ in range(4):
        r=least_squares(lambda x:ell_dist(p,mk(x)),x,loss='soft_l1',f_scale=0.5)
        x=r.x; d=ell_dist(p,mk(x))
        s=1.4826*np.median(np.abs(d-np.median(d)))+1e-6
        keep=np.abs(d)<max(trim*s,0.4)
        if keep.all(): break
        p=p[keep]
    e=mk(x); d=ell_dist(p,e)
    e.update(n_points=int(len(p)),rms_px=float(np.sqrt(np.mean(d**2))),arc_coverage_deg=arc_coverage(p,e))
    return e,p
def ring_con(guess,sigma=0.8,win=2.5,mode='edge',polarity=0,minstr=0.6,sectors=None,iters=4,name=''):
    """sectors: list of (a0,a1) screen angles (deg, atan2(dv,du) in [0,360)) to KEEP"""
    Ls=cv2.GaussianBlur(L,(0,0),sigma)
    e=dict(guess); e['b']=e['a']*RHO; e['theta_deg']=TH
    for it in range(iters):
        pts,ok,strength,tdeg,d=ring_points(e,Ls,win=win if it<2 else max(1.5,0.7*win),mode=mode,polarity=polarity,minstr=minstr)
        ang=np.rad2deg(np.arctan2(pts[:,1]-e['cy'],pts[:,0]-e['cx']))%360
        if sectors is not None:
            k=np.zeros(len(pts),bool)
            for a0,a1 in sectors:
                k|=((ang>=a0)&(ang<=a1)) if a0<=a1 else ((ang>=a0)|(ang<=a1))
            ok&=k
        e,p=fit_con(pts[ok],e)
    print(name,{k:(round(v,2) if isinstance(v,float) else v) for k,v in e.items()})
    return e,p
if __name__=='__main__':
    out={}
    # C: recess top edge, far arc: outward gradient positive (dark band inside -> light annulus outside)
    C,pC=ring_con(dict(cx=392,cy=354,a=88),polarity=+1,sectors=[(150,330)],name='C',win=3)
    Dc,pDc=ring_con(dict(cx=D['cx'],cy=D['cy'],a=D['a']),name='D_con')
    Ec,pEc=ring_con(dict(cx=E['cx'],cy=E['cy'],a=E['a']),name='E_con')
    # F: boss top edge; near side: inside light (top face) -> outside dark cone : negative outward gradient
    Fn,pFn=ring_con(dict(cx=394.2,cy=353.5,a=39.5),polarity=-1,sectors=[(340,200)],name='F_near',win=2.5)
    Fa,pFa=ring_con(dict(cx=394.2,cy=353.5,a=39.5),polarity=0,name='F_all',win=2.5)
    np.save('tmp_rings.npy',dict(C=C,pC=pC,D=D,pD=pD,E=E,pE=pE,Dc=Dc,Ec=Ec,Fn=Fn,pFn=pFn,Fa=Fa,pFa=pFa,TH=TH,RHO=RHO),allow_pickle=True)
    view('rings_all',290,265,500,445,6,[C,D,E,Fn,Fa],[pC,pD,pE,pFn,pFa])
    view('C_bottom',330,410,460,446,10,[C,D],[pC,pD])
    view('F_zoom',340,305,450,410,10,[E,Fn,Fa],[pE,pFn,pFa])

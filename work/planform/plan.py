# parallax-corrected plan (orthographic, bench-frame) coordinates for photo-02 geometry under a given rectification variant
import numpy as np
from scipy.spatial import cKDTree
from data import *
from geom2 import load_geom
from rect import normalise, M_from_pinhole
z=np.load(OUT+'/rect.npz')
def jac(M,p,e=1.0):
    p=np.asarray(p,float); return np.array([(hom(M,p+[e,0])-hom(M,p-[e,0]))[0]/(2*e),(hom(M,p+[0,e])-hom(M,p-[0,e]))[0]/(2*e)]).T
def variant_normal(lam):
    """lam=0: A (bench normal from the H decomposition, centred pinholes); lam=1: B1 (scene-02 hub normal)"""
    nA=z['nA']/np.linalg.norm(z['nA']); nB=pose02('1.0')['n']; nB=nB/np.linalg.norm(nB)
    n=(1-lam)*nA+lam*nB; return n/np.linalg.norm(n)
class Plan:
    def __init__(s,lam,use_heights=True,f=1124.,pp=(399.5,561.5)):
        s.lam=lam; n=variant_normal(lam); s.n=n
        Mp=M_from_pinhole(n,f,pp); s.M=normalise(Mp)
        s.nadir_px=np.array([pp[0]+f*n[0]/n[2],pp[1]+f*n[1]/n[2]])
        s.d=np.sqrt(abs(np.linalg.det(jac(s.M,s.nadir_px))/np.linalg.det(jac(Mp,s.nadir_px)))); s.F=hom(s.M,s.nadir_px)[0]
        s.G=load_geom('02')
        s.h={}; s.tree={}; s.shift={}
        for nm in ['union','loose']:
            st=np.load(f'{OUT}/stereoA_{nm}.npy'); h=st[:,2] if use_heights else np.zeros(len(st))
            assert len(st)==len(s.G[nm])
            X=hom(s.M,s.G[nm]); s.h[nm]=h; s.shift[nm]=-(X-s.F)*(h/s.d)[:,None]      # P = F + (X-F)(d-h)/d
            s.tree[nm]=cKDTree(s.G[nm])
    def on(s,nm,p_px):
        """plan coords of px points lying on outline nm ('union' or 'loose')"""
        p_px=np.atleast_2d(p_px); _,i=s.tree[nm].query(p_px); return hom(s.M,p_px)+s.shift[nm][i]
    def height_on(s,nm,p_px):
        _,i=s.tree[nm].query(np.atleast_2d(p_px)); return s.h[nm][i]
    def cut(s,c_px):
        """plan coords of a cut centreline: shift interpolated linearly between its two outline ends"""
        c_px=np.asarray(c_px,float); _,i0=s.tree['union'].query(c_px[0]); _,i1=s.tree['union'].query(c_px[-1])
        t=np.r_[0,np.cumsum(np.hypot(*np.diff(c_px,axis=0).T))]; t/=t[-1]
        sh=(1-t)[:,None]*s.shift['union'][i0]+t[:,None]*s.shift['union'][i1]
        return hom(s.M,c_px)+sh
if __name__=='__main__':
    for lam in [0,0.5,1]:
        P=Plan(lam); print('lam',lam,'n',np.round(P.n,4),'nadir px',np.round(P.nadir_px,1),'F',np.round(P.F,1),'d',round(P.d,1),'max |shift| union %.2f loose %.2f px'%(np.abs(P.shift['union']).max(),np.abs(P.shift['loose']).max()))

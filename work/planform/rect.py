# Two candidate metric rectifications of the bench plane, both exactly consistent between photos 02 and 05 through
# the bench-texture homography H (h0205.npz):
#  A: pinhole, principal point at the image centre, f = 1.0 x image height in both photos -> bench normal from the
#     decomposition of H (independent of the hub).
#  B: K-free: the hub circles (planes perpendicular to the fan axis) of BOTH photos must rectify to circles
#     (assumes the fan axis is normal to the bench; no assumption on f or the principal point).
import numpy as np, cv2
from scipy.optimize import least_squares
from lib import *
d=np.load('h0205.npz'); H=d['H']; Hi=np.linalg.inv(H)
REF=np.array([330.,900.])     # reference point in photo 02 (between strips and loose blade)
def hom(M,p):
    p=np.atleast_2d(np.asarray(p,float)); q=np.c_[p,np.ones(len(p))]@M.T; return q[:,:2]/q[:,2:3]
def normalise(M):
    """compose with a similarity so that at REF: unit local scale, image +u maps to +x, REF -> (0,0)"""
    e=0.5
    J=np.array([(hom(M,REF+[e,0])-hom(M,REF-[e,0]))[0]/(2*e),(hom(M,REF+[0,e])-hom(M,REF-[0,e]))[0]/(2*e)]).T
    s=1/np.sqrt(abs(np.linalg.det(J)))
    if np.linalg.det(J)<0: M=np.diag([1,-1,1.])@M; J=np.diag([1,-1.])@J
    ang=np.arctan2(J[1,0],J[0,0]); c,sn=np.cos(-ang),np.sin(-ang)
    S=np.array([[s*c,-s*sn,0],[s*sn,s*c,0],[0,0,1]])
    M=S@M; t=hom(M,REF)[0]; T=np.eye(3); T[:2,2]=-t
    return T@M
def M_from_pinhole(n,f,pp):
    n=np.asarray(n,float); n=n/np.linalg.norm(n)
    if n[2]>0: n=-n
    e1=np.array([1.,0,0])-n[0]*n; e1/=np.linalg.norm(e1); e2=np.cross(n,e1)
    if e2[1]<0: e2=-e2
    Kinv=np.array([[1/f,0,-pp[0]/f],[0,1/f,-pp[1]/f],[0,0,1]])
    # X = r/(n.r)*(-1): homogeneous (e1.r, e2.r, -n.r)
    return np.array([e1,e2,-n])@Kinv
def M_from_lab(l1,l2,al,be,c=(399.5,561.5),sc=1000.):
    N=np.array([[1/sc,0,-c[0]/sc],[0,1/sc,-c[1]/sc],[0,0,1]])
    P=np.array([[1,0,0],[0,1,0],[l1,l2,1.]]); A=np.array([[1/be,-al/be,0],[0,1,0],[0,0,1.]])
    return A@P@N
def lab_from_M(M,c=(399.5,561.5),sc=1000.):
    N=np.array([[1/sc,0,-c[0]/sc],[0,1/sc,-c[1]/sc],[0,0,1]])
    Mn=M@np.linalg.inv(N)
    l=Mn[2]/Mn[2,2]
    I=np.linalg.solve(Mn.astype(complex),np.array([1,1j,0]))
    z=I[0]/I[1]
    return l[0],l[1],z.real,abs(z.imag)
def circ_res(p):
    x,y=p[:,0],p[:,1]; A=np.c_[2*x,2*y,np.ones(len(x))]; b=x*x+y*y
    s,_,_,_=np.linalg.lstsq(A,b,rcond=None); r=np.sqrt(s[2]+s[0]**2+s[1]**2)
    return np.hypot(x-s[0],y-s[1])-r, r, s[:2]
E2=np.load(W+'/scene02/hub_edges.npz'); E5=np.load(W+'/scene05/hub_edges.npz')
sets2=['recess_top_edge','recess_floor_edge','boss_base','boss_top_edge']
sets5=['recess_top_edge','recess_floor_edge','boss_base','boss_top_edge']
def resid(par,detail=False):
    M=M_from_lab(*par); out=[]; info={}
    for nm in sets2:
        r,R,c=circ_res(hom(M,E2[nm])); out.append(r/R*100/np.sqrt(len(r))*10); info['02_'+nm]=(np.sqrt((r**2).mean()),R)
    M5=M@Hi
    for nm in sets5:
        r,R,c=circ_res(hom(M5,E5[nm])); out.append(r/R*100/np.sqrt(len(r))*10); info['05_'+nm]=(np.sqrt((r**2).mean()),R)
    return info if detail else np.concatenate(out)
if __name__=='__main__':
    P2=pose02('1.0'); P5=pose05()
    # --- A ---
    K2=np.array([[1124,0,399.5],[0,1124,561.5],[0,0,1.]]); K5=np.array([[1360,0,476.5],[0,1360,679.5],[0,0,1.]])
    Hn=np.linalg.inv(K5)@H@K2; S=np.linalg.svd(Hn,compute_uv=False); Hn/=S[1]
    _,Rs,ts,ns=cv2.decomposeHomographyMat(Hn,np.eye(3))
    sols=[(R,t.ravel(),n.ravel()) for R,t,n in zip(Rs,ts,ns) if n.ravel()[2]<0]; sols.sort(key=lambda s:s[2][2])
    Rrel,trel,nA=sols[0]
    MA=normalise(M_from_pinhole(nA,1124,(399.5,561.5)))
    # --- scenes' hub normals (pinhole, centre pp) ---
    MH2=normalise(M_from_pinhole(P2['n'],P2['f'],P2['pp'])); MH5=M_from_pinhole(P5['n'],P5['f'],P5['pp'])
    # --- B ---
    p0=lab_from_M(MH2)
    print('start (scene02 hub normal) lab',np.round(p0,5)); i0=resid(p0,True)
    for k,v in i0.items(): print('   %-22s rms %.3f (R=%.1f)'%(k,v[0],v[1]))
    sol=least_squares(resid,p0,x_scale=[0.01,0.01,0.01,0.01])
    print('B solution lab',np.round(sol.x,5),'cost',sol.cost); iB=resid(sol.x,True)
    for k,v in iB.items(): print('   %-22s rms %.3f (R=%.1f)'%(k,v[0],v[1]))
    MB=normalise(M_from_lab(*sol.x))
    # only-02 and only-05 hub solutions for comparison
    pA=lab_from_M(MA); print('A lab',np.round(pA,5)); iA=resid(pA,True)
    for k,v in iA.items(): print('   %-22s rms %.3f (R=%.1f)'%(k,v[0],v[1]))
    # covariance of B
    J=sol.jac; cov=np.linalg.inv(J.T@J)*2*sol.cost/(len(sol.fun)-4); print('B sigma',np.sqrt(np.diag(cov)))
    # nadir-equivalent for pinhole centre-pp f=1.0: vanishing line -> implied normal
    def nadir(M,f=1124,pp=(399.5,561.5)):
        l=M[2]; K=np.array([[f,0,pp[0]],[0,f,pp[1]],[0,0,1.]]); n=K.T@l; n/=np.linalg.norm(n); n=-n if n[2]>0 else n
        return n,(pp[0]+f*n[0]/n[2],pp[1]+f*n[1]/n[2])
    for nm,M in [('A',MA),('B',MB),('hub02',MH2)]:
        print(nm,'normal if pinhole centre-pp f=1.0H:',np.round(nadir(M)[0],4),'nadir px',np.round(nadir(M)[1],1))
    np.savez('rect.npz',MA=MA,MB=MB,MH2=MH2,MH5=normalise(MH5@H)@Hi if False else MH5,H=H,Rrel=Rrel,trel=trel,nA=nA,labB=sol.x,covB=cov)
    # local scale / anisotropy comparisons at the strips and the loose blade (photo 02 px)
    def jac(M,p,e=1.0):
        return np.array([(hom(M,p+[e,0])-hom(M,p-[e,0]))[0]/(2*e),(hom(M,p+[0,e])-hom(M,p-[0,e]))[0]/(2*e)]).T
    for nm,pt in [('strips',(222,890)),('loose',(437,900)),('hub',(395,355))]:
        for nmM,M in [('A',MA),('B',MB),('hub02',MH2)]:
            J=jac(M,np.array(pt,float)); print(nm,nmM,'J=',np.round(J,4).tolist(),'sx %.4f sy %.4f'%(np.linalg.norm(J[:,0]),np.linalg.norm(J[:,1])))

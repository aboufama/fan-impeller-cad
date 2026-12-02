# Independent re-derivation of hub dimensions in mm: rule homography -> bench plane (for assumed f), coaxial-circle hub model
# fitted to MY re-traced edges (corrected feature identification: thin dark line = recess FLOOR edge all round; band outer boundary = recess TOP edge).
import sys
from verify_common import *
from scipy.optimize import least_squares
R=json.load(open(D+'ruler.json')); Hm=np.array(R['homography_rule_to_image']['matrix'])
c=np.array(json.load(open(D+'contour_fan.json')))
T4=np.load(D+'verify_ell_traces4.npy',allow_pickle=True).item(); TOP=np.load(D+'verify_ell_top.npy',allow_pickle=True).item(); FIN=np.load(D+'verify_ell_final.npy',allow_pickle=True).item()
Hj=json.load(open(D+'hub.json'))
obs=dict(floor=T4['dark']['P'][::3],top=TOP['P'][TOP['inl_con']][::2],boss=FIN['boss_top_edge']['P'][::3],
         sil_far=FIN['wall_silhouette_far']['P'][::2],sil_left=c[963:1021][::2],rim=np.vstack([c[317:343],c[3209:3243]])[::2])
rl=Hj['hub_wall_tangent_lines'][0]['points']; obs['sil_right']=np.c_[np.linspace(rl[0][0],rl[1][0],13),np.linspace(rl[0][1],rl[1][1],13)]
PP=np.array([(W-1)/2,(H-1)/2])
def bench(f):
    K=np.array([[f,0,PP[0]],[0,f,PP[1]],[0,0,1.0]]); M=np.linalg.inv(K)@Hm
    lam=np.linalg.norm(M[:,0])/25.4; r1=M[:,0]/np.linalg.norm(M[:,0]); r2=M[:,1]/np.linalg.norm(M[:,1])
    width=np.linalg.norm(M[:,1])/lam; nonorth=np.degrees(np.arcsin(r1@r2))
    r2o=r2-(r1@r2)*r1; r2o/=np.linalg.norm(r2o); t=M[:,2]/lam
    n=np.cross(r1,r2o); 
    if n@t>0: n=-n          # n points from the bench toward the camera
    return dict(K=K,n=n,r1=r1,r2=r2o,t=t,width=width,nonorth=nonorth,d_r=n@t)
def proj(K,X):
    x=X@K.T; return x[:,:2]/x[:,2:3]
def frame(a):
    e1=np.cross(a,[1.0,0,0]); e1/=np.linalg.norm(e1); e2=np.cross(a,e1); return e1,e2
PHI=np.radians(np.arange(0,360,0.5)); CP,SP=np.cos(PHI),np.sin(PHI)
def circle(K,O,a,e1,e2,Rr,z):
    X=O+z*a+Rr*(CP[:,None]*e1+SP[:,None]*e2); return proj(K,X)
def d_poly(P,Q):
    """distance of points P to closed polyline Q (segments)"""
    A=Q; B=np.roll(Q,-1,axis=0); AB=B-A; L2=(AB**2).sum(1)
    AP=P[:,None,:]-A[None]; t=np.clip((AP*AB[None]).sum(2)/L2[None],0,1)
    C=A[None]+t[...,None]*AB[None]; return np.sqrt(((P[:,None,:]-C)**2).sum(2)).min(1)
def model(q,B,g,axis_free):
    K=B['K']; n=B['n']
    al,be,Hw,Ro,rho,Rt,Rf,dep,Rb,zb=q[:10]
    a=n.copy()
    if axis_free:
        a=n+q[10]*B['r1']+q[11]*B['r2']; a/=np.linalg.norm(a)
    e1,e2=frame(a)
    # origin: on plane n.X = d_r - 0.8 + g + Hw (height of the top-face centre above the bench; g = bottom-rim centre lift)
    O=B['t']+al*B['r1']+be*B['r2']+(-0.8+g+Hw)*n
    return K,O,a,e1,e2,(Hw,Ro,rho,Rt,Rf,dep,Rb,zb)
def outline(K,O,a,e1,e2,Hw,Ro,rho):
    pts=[circle(K,O,a,e1,e2,Ro,-Hw)[::4],circle(K,O,a,e1,e2,Ro,-rho)[::4]]
    for psi in np.radians([15,30,45,60,75,90]):
        pts.append(circle(K,O,a,e1,e2,Ro-rho+rho*np.cos(psi),-rho+rho*np.sin(psi))[::4])
    Pp=np.vstack(pts).astype(np.float32); hull=cv2.convexHull(Pp)[:,0,:].astype(np.float64)
    return hull
def resid(q,B,g,axis_free,parts=False):
    K,O,a,e1,e2,(Hw,Ro,rho,Rt,Rf,dep,Rb,zb)=model(q,B,g,axis_free)
    r={}
    r['floor']=d_poly(obs['floor'],circle(K,O,a,e1,e2,Rf,-dep))
    r['top']=d_poly(obs['top'],circle(K,O,a,e1,e2,Rt,0.0))
    r['boss']=d_poly(obs['boss'],circle(K,O,a,e1,e2,Rb,zb))
    r['rim']=d_poly(obs['rim'],circle(K,O,a,e1,e2,Ro,-Hw))
    hull=outline(K,O,a,e1,e2,Hw,Ro,rho)
    for k in ('sil_far','sil_left','sil_right'): r[k]=d_poly(obs[k],hull)
    if parts: return r,hull
    wts=dict(floor=1,top=0.7,boss=1,rim=1,sil_far=0.7,sil_left=1,sil_right=1.5)
    return np.concatenate([r[k]*wts[k] for k in r])
def run(f,g,axis_free):
    B=bench(f)
    # initial guess: centre ray through (481,590) intersect plane at height ~26 above bench
    ray=np.linalg.inv(B['K'])@np.array([481.0,590.0,1.0]); s=(B['d_r']-0.8+g+26)/(B['n']@ray); X0=s*ray-B['t']
    q0=[X0@B['r1'],X0@B['r2'],26,39,4,28,26.5,2,12.5,1.0]+([0,0] if axis_free else [])
    lo=[-400,-400,10,30,0.2,20,18,0.2,8,-3]+([-0.4,-0.4] if axis_free else []); hi=[400,400,40,50,12,35,33,6,18,5]+([0.4,0.4] if axis_free else [])
    sol=least_squares(resid,q0,args=(B,g,axis_free),loss='soft_l1',f_scale=1.0,bounds=(lo,hi),x_scale=[10,10,5,5,2,5,5,1,3,1]+([0.05,0.05] if axis_free else []))
    r,hull=resid(sol.x,B,g,axis_free,parts=True)
    K,O,a,e1,e2,dims=model(sol.x,B,g,axis_free)
    tilt=np.degrees(np.arccos(np.clip(a@B['n'],-1,1)))
    view=np.degrees(np.arccos(abs(a@(O/np.linalg.norm(O)))))
    out=dict(f=f,g=g,axis_free=axis_free,OD=2*dims[1],Hw=dims[0],rho=dims[2],D_recess_top=2*dims[3],D_recess_floor=2*dims[4],recess_depth=dims[5],D_boss_top=2*dims[6],boss_top_z=dims[7],
             rms_all=float(np.sqrt(np.mean(np.concatenate(list(r.values()))**2))),rms={k:float(np.sqrt(np.mean(v**2))) for k,v in r.items()},tilt_from_bench_normal=float(tilt),view_angle_axis_to_ray=float(view),
             dist_cam_to_hub_mm=float(np.linalg.norm(O)),px_per_mm_at_hub=float(f/np.linalg.norm(O)),rule_width_mm=float(B['width']),rule_nonorth_deg=float(B['nonorth']),q=sol.x.tolist(),O=O.tolist(),axis=a.tolist())
    return out,(K,O,a,e1,e2,dims,hull)
if __name__=='__main__':
    res=[]
    for f in (1000.0,1123.0,1300.0,1572.0):
        for axis_free in (False,True):
            for g in (0.0,5.0,10.0):
                o,_=run(f,g,axis_free); res.append(o)
                print('f=%4.0f g=%2.0f axis_%s OD=%.2f Hw=%.2f rho=%.2f Drt=%.2f Drf=%.2f dep=%.2f Dboss=%.2f zb=%+.2f | rms %.2f (floor %.2f top %.2f boss %.2f rim %.2f silF %.2f silL %.2f silR %.2f) tilt %.1f view %.1f px/mm %.3f ruleW %.2f'%(
                    f,g,'free ' if axis_free else 'fixed',o['OD'],o['Hw'],o['rho'],o['D_recess_top'],o['D_recess_floor'],o['recess_depth'],o['D_boss_top'],o['boss_top_z'],o['rms_all'],*[o['rms'][k] for k in ('floor','top','boss','rim','sil_far','sil_left','sil_right')],o['tilt_from_bench_normal'],o['view_angle_axis_to_ray'],o['px_per_mm_at_hub'],o['rule_width_mm']))
    atomic_json(res,D+'verify_scale_grid.json',indent=1)

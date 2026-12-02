import json, numpy as np, cv2
from verify_lib import *
from verify_ell import *
hub=json.load(open(D+'hub.json'))
F={f['name']:f for f in hub['features']}
g=gray_smooth(0.6)
res={}
def angdiff(a,b): return (a-b+180)%360-180
def report(name,pts,phi,seed,fixed=None,fscale=0.3):
    e,d,inl=fit_ellipse_robust(pts,fscale=fscale,fixed=fixed)
    s=seed
    print(f"{name:20s} n={e['n_points']:4d} inl={e['n_inliers']:4d} arc={e['arc_coverage_deg']:5.0f} rms={e['rms_px']:.3f} | mine: cx={e['cx']:.2f} cy={e['cy']:.2f} a={e['a']:.2f} b={e['b']:.2f} th={e['theta_deg']:.2f} b/a={e['b']/e['a']:.4f}")
    print(f"{'':20s} author: cx={s['cx']:.2f} cy={s['cy']:.2f} a={s['a']:.2f} b={s['b']:.2f} th={s['theta_deg']:.2f} b/a={s['b']/s['a']:.4f}  | sd(mine)={np.round(e['param_sd'],3)}")
    # distance between the two curves, sampled on mine
    pm=ell_pts(e,360); dd,_=ell_dist(pm,s)
    # only over the arc actually covered by inlier points
    _,tin=ell_dist(pts[inl],e)
    cov=np.zeros(360,bool); cov[(np.round(tin).astype(int))%360]=True
    cov=np.convolve(np.r_[cov,cov,cov],np.ones(7),'same')[360:720]>0
    print(f"{'':20s} curve separation on covered arc: mean={dd[cov].mean():+.2f} max|.|={np.abs(dd[cov]).max():.2f} px ; whole ellipse max|.|={np.abs(dd).max():.2f}")
    return e,inl
out={}
# ---- recess_floor_edge: bright (floor) -> dark going outward, full circle
s=F['recess_floor_edge']
p,st,phi,dr=ray_edges(g,s,-1,win=4.0)
ok=st>np.percentile(st,10)
e,inl=report('recess_floor_edge',p[ok],phi[ok],s); out['recess_floor_edge']=(e,p[ok],inl)
# ---- recess_top_edge: dark (step wall) -> bright going outward; far/left half only
s=F['recess_top_edge']
p,st,phi,dr=ray_edges(g,s,+1,win=4.0)
np.save(D+'verify_rt_all.npy',np.c_[p,st,phi,dr])
ok=(st>1.5)
e,inl=report('recess_top_edge(all)',p[ok],phi[ok],s); out['recess_top_edge_all']=(e,p[ok],inl)
far=ok&(phi>=150)&(phi<=330)
e,inl=report('recess_top_edge(far)',p[far],phi[far],s); out['recess_top_edge_far']=(e,p[far],inl)
# ---- boss_base: dark (cone wall) -> bright (floor) going outward
s=F['boss_base']
p,st,phi,dr=ray_edges(g,s,+1,win=3.5)
ok=st>1.0
e,inl=report('boss_base(all)',p[ok],phi[ok],s); out['boss_base']=(e,p[ok],inl)
strong=st>4
e2,inl2=report('boss_base(strong)',p[strong],phi[strong],s); out['boss_base_strong']=(e2,p[strong],inl2)
# ---- boss_top_edge: bright (top) -> dark (cone) outward
s=F['boss_top_edge']
p,st,phi,dr=ray_edges(g,s,-1,win=3.5)
ok=st>2.0
e,inl=report('boss_top_edge',p[ok],phi[ok],s); out['boss_top_edge']=(e,p[ok],inl)
# ---- bore: dark -> bright outward
s=F['bore']
p,st,phi,dr=ray_edges(g,s,+1,win=4.0,nphi=360,sig_r=0.6)
ok=st>5
e,inl=report('bore(all strong)',p[ok],phi[ok],s,fscale=0.3); out['bore_all']=(e,p[ok],inl)
np.save(D+'verify_bore_pts.npy',np.c_[p,st,phi,dr])
import pickle; pickle.dump(out,open(D+'verify_ell_out.pkl','wb'))

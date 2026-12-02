from verify_ell import *
I=lin_img(); lum=I@np.array([0.0722,0.7152,0.2126])
h=json.load(open(D+('hub.json.orig' if os.path.exists(D+'hub.json.orig') else 'hub.json')))
F={f['name']:f for f in h['features']}
res={}; PTS={}
def run(name, mode, w, centre=C0, arc=None, sig_r=1.0, tol=0.6, fix_shape=None, rmax=RMAX, min_st_frac=0.25, src=None):
    Ip,r,ph=polar(lum,c=np.array(centre),rmax=rmax)
    e0=F[src or name]; r0=ell_radius_about(e0,ph,c=np.array(centre))
    rr,st,P=ray_edges(Ip,r,ph,r0-w,r0+w,mode,sig_r=sig_r,c=np.array(centre))
    ok=np.isfinite(rr)
    if arc is not None:
        d=np.rad2deg(ph)
        m=np.zeros(len(ph),bool)
        for a,b in arc: m|=((d>=a)&(d<=b)) if a<=b else ((d>=a)|(d<=b))
        ok&=m
    thr=min_st_frac*np.median(st[ok]); ok&=st>thr
    e,inl=robust_fit(P[ok],tol=tol,fix_shape=fix_shape)
    cov=np.rad2deg(ph[ok][inl]); 
    e['arc_deg_covered']=float(len(np.unique(np.round(cov)))); e['mode']=mode
    res[name]=e; PTS[name]=P[ok][inl]; PTS[name+'_all']=P[ok]
    a=F[name]
    print('%-20s mode=%-4s n=%3d/%3d rms=%.2f | mine cx %.2f cy %.2f a %.2f b %.2f th %.1f b/a %.4f | author cx %.2f cy %.2f a %.2f b %.2f th %.1f | d: %+.2f %+.2f %+.2f %+.2f %+.1f'%(name,mode,e['n'],e['n_all'],e['rms'],e['cx'],e['cy'],e['a'],e['b'],e['theta_deg'],e['b']/e['a'],a['cx'],a['cy'],a['a'],a['b'],a['theta_deg'],e['cx']-a['cx'],e['cy']-a['cy'],e['a']-a['a'],e['b']-a['b'],e['theta_deg']-a['theta_deg']))
    # max radial difference between the two ellipses around the circle
    pa=ell_pts(a,360); d=ell_dist(e,pa); print('    author-ellipse points vs my ellipse: mean %+.2f  max |d| %.2f px  (at phi %.0f deg)'%(d.mean(),np.abs(d).max(),np.rad2deg(np.arctan2(pa[np.argmax(np.abs(d)),1]-e['cy'],pa[np.argmax(np.abs(d)),0]-e['cx']))))
    return e
if __name__=='__main__':
    run('boss_top_edge','drop',4.0,centre=(496.0,462.6))
    run('boss_base','rise',4.0,centre=(498.7,467.8))
    run('recess_floor_edge','drop',3.0,arc=[(165,360),(0,15)])   # far side: bright floor -> grey band
    res['recess_floor_edge_far']=res.pop('recess_floor_edge'); PTS['recess_floor_edge_far']=PTS.pop('recess_floor_edge')
    run('recess_floor_edge','min',3.0,arc=[(25,150)],sig_r=0.8)
    res['recess_floor_edge_nearline']=res.pop('recess_floor_edge'); PTS['recess_floor_edge_nearline']=PTS.pop('recess_floor_edge')
    run('recess_top_edge','rise',4.0,arc=[(170,360),(0,20)],sig_r=1.5,tol=0.8)
    run('bore','rise',4.0,centre=(496.0,462.8),rmax=30)
    np.savez(D+'verify_ell_pts.npz',**PTS)
    json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)

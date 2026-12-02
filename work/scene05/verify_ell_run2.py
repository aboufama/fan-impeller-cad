from verify_ell_run import *
d=np.load(D+"verify_ell_pts.npz"); res.update(json.load(open(D+"verify_ell_fits.json")))
a=F['recess_floor_edge']
def cmp(name,e,a):
    pa=ell_pts(a,360); dd=ell_dist(e,pa)
    print('%-34s n=%d rms=%.2f cx %.2f cy %.2f a %.2f b %.2f th %.2f b/a %.4f | vs author d: %+.2f %+.2f %+.2f %+.2f %+.1f | ellipse-to-ellipse mean %+.2f max %.2f'%(name,e.get('n',0),e.get('rms',0),e['cx'],e['cy'],e['a'],e['b'],e['theta_deg'],e['b']/e['a'],e['cx']-a['cx'],e['cy']-a['cy'],e['a']-a['a'],e['b']-a['b'],e['theta_deg']-a['theta_deg'],dd.mean(),np.abs(dd).max()))
P=np.vstack([d['recess_floor_edge_far'],d['recess_floor_edge_nearline']])
e,inl=robust_fit(P,tol=0.8); cmp('recess_floor combined (mine)',e,a); res['recess_floor_edge']=e
# residuals of each part w.r.t. combined fit
for k in ('recess_floor_edge_far','recess_floor_edge_nearline'):
    r=ell_dist(e,d[k]); print('   ',k,'resid mean %+.2f rms %.2f'%(r.mean(),np.sqrt((r**2).mean())))
# author's own points
ae=np.load(D+'hub_edges.npz'); print(list(ae.keys()))
for k in ('recess_floor_edge_far_step','recess_floor_edge_near_line','recess_floor_edge','recess_top_edge','boss_base','boss_top_edge','bore','wall_silhouette_far','wall_bottom_rim'):
    if k in ae:
        r=ell_dist(e if 'floor' in k else res.get(k,F.get(k)),ae[k]) if (k in res or 'floor' in k) else None
        if r is not None: print('    author pts %-30s n=%d vs my ellipse: mean %+.2f rms %.2f'%(k,len(ae[k]),r.mean(),np.sqrt((r**2).mean())))
# recess top: constrained shape variants
Pt=d['recess_top_edge']
at=F['recess_top_edge']
cmp('recess_top free (mine)',res['recess_top_edge'],at)
e2,_=robust_fit(Pt,tol=0.8,fix_shape=(e['b']/e['a'],e['theta_deg'])); cmp('recess_top shape=floor (mine)',e2,at); res['recess_top_edge_shapefixed']=e2
json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)
# radial separation floor edge vs top edge around the circle
ph=np.deg2rad(np.arange(0,360,15))
for nm,et in (('author top',at),('my free top',res['recess_top_edge']),('my shape-fixed top',e2)):
    rf=ell_radius_about(e,ph); rt=ell_radius_about(et,ph)
    print(nm,'band width (top - floor) by phi 0..345 step 15:',np.round(rt-rf,1).tolist())

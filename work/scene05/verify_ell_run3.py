from verify_ell_run import *
res.update(json.load(open(D+"verify_ell_fits.json"))); d=np.load(D+'verify_ell_pts.npz')
Ip,r,ph=polar(lum); Is=gaussian_filter1d(Ip,2.0/DPHI,axis=1,mode='wrap'); Is=gaussian_filter1d(Is,0.6/DR,axis=0)
ef=res['recess_floor_edge']; rf=ell_radius_about(ef,ph)
pk=[]; 
for j,p in enumerate(np.rad2deg(ph)):
    if not (40<=p<=140): continue
    m=np.where((r>=rf[j]+2.5)&(r<=rf[j]+10))[0]
    k=m[np.argmax(Is[m,j])]
    if k in (m[0],m[-1]): continue
    pk.append([C0[0]+r[k]*np.cos(ph[j]),C0[1]+r[k]*np.sin(ph[j]),r[k]-rf[j]])
pk=np.array(pk); print('near-side highlight peaks: n=%d, offset from floor edge: mean %.2f sd %.2f px'%(len(pk),pk[:,2].mean(),pk[:,2].std()))
at=F['recess_top_edge']
for nm,e in (('author',at),('my free far-arc',res['recess_top_edge'])):
    dd=ell_dist(e,pk[:,:2]); print('  near highlight peaks vs %s top-edge ellipse: mean %+.2f rms %.2f'%(nm,dd.mean(),np.sqrt((dd**2).mean())))
P=np.vstack([d['recess_top_edge'],pk[:,:2]])
e,inl=robust_fit(P,tol=1.5)
pa=ell_pts(at,360); dd=ell_dist(e,pa)
print('recess_top far-rise + near-highlight: n=%d rms %.2f cx %.2f cy %.2f a %.2f b %.2f th %.2f b/a %.4f | vs author: %+.2f %+.2f %+.2f %+.2f %+.1f ; ellipse-to-ellipse mean %+.2f max %.2f'%(e['n'],e['rms'],e['cx'],e['cy'],e['a'],e['b'],e['theta_deg'],e['b']/e['a'],e['cx']-at['cx'],e['cy']-at['cy'],e['a']-at['a'],e['b']-at['b'],e['theta_deg']-at['theta_deg'],dd.mean(),np.abs(dd).max()))
res['recess_top_edge_far_plus_near_highlight']=e
np.save(D+'verify_recess_top_near_peaks.npy',pk)
json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)

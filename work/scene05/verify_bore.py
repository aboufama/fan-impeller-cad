from verify_ell_run import *
res.update(json.load(open(D+"verify_ell_fits.json")))
b=F['bore']; bt=res['boss_top_edge']
c=(496.0,462.8)
Ip,r,ph=polar(lum,c=np.array(c),rmax=30)
# half-level contour of the dark opening: level between dark interior and boss top
Is=gaussian_filter1d(Ip,2/DPHI,axis=1,mode='wrap')
inner=np.median(Ip[(r<4)]); outer=np.median(Ip[(r>16)&(r<22)]); lev=0.5*(inner+outer)
print('interior lum %.3f boss-top lum %.3f'%(inner,outer))
rr=[]
for j in range(len(ph)):
    p=Is[:,j]; k=np.where((p[:-1]<lev)&(p[1:]>=lev))[0]
    k=k[(r[k]>2)]
    rr.append(r[k[0]]+DR*(lev-p[k[0]])/(p[k[0]+1]-p[k[0]]) if len(k) else np.nan)
rr=np.array(rr); P=np.c_[c[0]+rr*np.cos(ph),c[1]+rr*np.sin(ph)]
deg=np.rad2deg(ph)
for a in range(0,360,20): print('phi %3d r %.2f'%(a,rr[int(a/DPHI)]),end=' | ')
print()
# round part: phi where radius is near the max plateau -> fit with boss-top shape
shape=(bt['b']/bt['a'],bt['theta_deg'])
round_m=(deg>=170)|(deg<=10)   # upper half (screen up = phi 180..360)
e,inl=robust_fit(P[round_m&np.isfinite(rr)],tol=0.5,fix_shape=shape)
print('round part (phi 170..370), boss-top shape: n=%d rms %.2f cx %.2f cy %.2f a %.2f b %.2f | author cx %.2f cy %.2f a %.2f b %.2f'%(e['n'],e['rms'],e['cx'],e['cy'],e['a'],e['b'],b['cx'],b['cy'],b['a'],b['b']))
# which rays belong to the round part according to the fit
dd=ell_dist(e,P); onround=np.abs(dd)<0.6
runs=deg[onround]; print('rays on the fitted round outline: %d of %d; phi range of the non-round (chord) part: %.0f..%.0f'%(onround.sum(),len(deg),deg[~onround&np.isfinite(rr)].min(),deg[~onround&np.isfinite(rr)].max()))
e2,_=robust_fit(P[onround],tol=0.5,fix_shape=shape)
print('refit all on-round rays: n=%d rms %.2f cx %.2f cy %.2f a %.2f b %.2f'%(e2['n'],e2['rms'],e2['cx'],e2['cy'],e2['a'],e2['b']))
e3,_=robust_fit(P[onround],tol=0.5)
print('free fit on-round rays: cx %.2f cy %.2f a %.2f b %.2f th %.1f'%(e3['cx'],e3['cy'],e3['a'],e3['b'],e3['theta_deg']))
# chord: points not on round
Q=P[~onround&np.isfinite(rr)]
# robust line fit (PCA + trimming)
for it in range(4):
    m=Q.mean(0); u,s,vt=np.linalg.svd(Q-m); dvec=vt[0]; nvec=vt[1]; dist=(Q-m)@nvec
    keep=np.abs(dist)<max(2.0*np.std(dist),0.4); Q=Q[keep]
if dvec[0]<0: dvec=-dvec
nvec=np.array([-dvec[1],dvec[0]])
dc=(m-np.array([e2['cx'],e2['cy']]))@nvec
print('chord: n=%d point (%.2f,%.2f) dir (%.3f,%.3f) angle %.1f deg rms %.2f; distance from round centre %.2f px = %.2f of semi-major a, %.2f of the radius along the chord normal'%(len(Q),m[0],m[1],dvec[0],dvec[1],np.rad2deg(np.arctan2(dvec[1],dvec[0])),np.sqrt((dist[keep]**2).mean()),abs(dc),abs(dc)/e2['a'],abs(dc)/ell_radius_about(e2,[np.arctan2(nvec[1],nvec[0])],c=np.array([e2['cx'],e2['cy']]))[0]))
print('author chord: point',b['chord']['point'],'angle',b['chord']['angle_deg'],'dist',b['chord']['distance_from_centre_px'])
res['bore_round']=e2; res['bore_chord']=dict(point=m.tolist(),direction=dvec.tolist(),distance_from_centre_px=float(abs(dc)),n=int(len(Q)))
json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)
np.save(D+'verify_bore_pts.npy',P)

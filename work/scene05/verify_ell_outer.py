from verify_ell_run import *
res.update(json.load(open(D+"verify_ell_fits.json")))
P=np.array(json.load(open(D+'contour_fan.json'))['points'])
ae=np.load(D+'hub_edges.npz')
aw=F['wall_silhouette_far']
# hub-outline arcs of the fan contour in the 3 gaps: take contour points within 3 px of the author's ellipse, split by index
d=ell_dist(aw,P); near=np.abs(d)<2.5
idx=np.where(near)[0]; runs=[]
for i in idx:
    if runs and i-runs[-1][1]<=2: runs[-1][1]=i
    else: runs.append([i,i])
runs=[r for r in runs if r[1]-r[0]>=15]
print('contour runs near the far-silhouette ellipse:',[(a,b,P[a].round(0).tolist(),P[b].round(0).tolist()) for a,b in runs])
def arcpts(a,b,trim=4): return P[a+trim:b-trim+1]
gaps=[r for r in runs if not (P[r[0],0]>600 and P[r[0],1]>400)]   # exclude right flank / near side
G=np.vstack([arcpts(a,b) for a,b in gaps])
ang=np.rad2deg(np.arctan2(G[:,1]-aw['cy'],G[:,0]-aw['cx']))%360
print('gap points: n=%d, phi range %.0f..%.0f'%(len(G),ang.min(),ang.max()))
e,inl=robust_fit(G,tol=0.5)
def cmp(name,e,a):
    pa=ell_pts(a,720); ang=np.rad2deg(np.arctan2(pa[:,1]-a['cy'],pa[:,0]-a['cx']))%360
    dd=ell_dist(e,pa); m=(ang>=125)&(ang<=305)
    print('%-34s n=%d rms=%.2f cx %.2f cy %.2f a %.2f b %.2f th %.2f b/a %.4f | vs author d: %+.2f %+.2f %+.2f %+.2f %+.1f | ell-to-ell over data arc 125..305: mean %+.2f max %.2f ; whole: max %.2f'%(name,e.get('n',0),e.get('rms',0),e['cx'],e['cy'],e['a'],e['b'],e['theta_deg'],e['b']/e['a'],e['cx']-a['cx'],e['cy']-a['cy'],e['a']-a['a'],e['b']-a['b'],e['theta_deg']-a['theta_deg'],dd[m].mean(),np.abs(dd[m]).max(),np.abs(dd).max()))
cmp('silhouette: gap arcs only, free',e,aw); res['wall_silhouette_far_gaps_free']=e
# author's points residuals vs author's ellipse, split gap/on-blade
Pa=ae['wall_silhouette_far']; da=ell_dist(aw,Pa); print('author pts vs author ellipse: rms %.2f'%np.sqrt((da**2).mean()))
m=cv2.imread(D+'mask_fan.png',0); 
# independent trace of the hub outline over blade surfaces: radial L profile 'rise or drop'? examine sign: sample both
L=cv2.cvtColor(img(),cv2.COLOR_BGR2LAB)[:,:,0].astype(np.float64)
c=np.array([aw['cx'],aw['cy']])
Ip,r,ph=polar(lum,c=c); r0=ell_radius_about(aw,ph,c=c)
for mode in ('drop','rise'):
    rr,st,Pp=ray_edges(Ip,r,ph,r0-4,r0+4,mode,sig_r=1.2,sig_t=2.0,c=c)
    deg=np.rad2deg(ph)
    for (a,b,nm) in ((155,190,'on blade 5'),(218,266,'on blade 0'),(300,328,'on blade 1')):
        mm=(deg>=a)&(deg<=b)&np.isfinite(rr)
        if mm.sum()>5:
            dd=ell_dist(aw,Pp[mm]); dg=ell_dist(e,Pp[mm])
            print('  %s %-11s n=%3d strength med %.4f ; vs author ellipse mean %+.2f sd %.2f ; vs my gap-only ellipse mean %+.2f sd %.2f'%(mode,nm,mm.sum(),np.median(st[mm]),dd.mean(),dd.std(),dg.mean(),dg.std()))
    np.save(D+'verify_sil_onblade_%s.npy'%mode,np.c_[deg,rr,st,Pp])
json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)
np.save(D+'verify_sil_gap_pts.npy',G)

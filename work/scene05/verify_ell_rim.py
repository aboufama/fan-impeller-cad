from verify_ell_run import *
res.update(json.load(open(D+"verify_ell_fits.json")))
P=np.array(json.load(open(D+'contour_fan.json'))['points'])
ae=np.load(D+'hub_edges.npz')
ar=F['wall_bottom_rim']; aw=F['wall_silhouette_far']
arcs={'right_upper(scar,ignored)':P[1059:1102],'right_lower':P[1126:1174],'bottom':P[1362:1397]}
for k,v in arcs.items(): print(k,len(v),v[0].round(1),v[-1].round(1))
def show(nm,e):
    s=' | '.join('%s mean %+.2f rms %.2f'%(k.split('(')[0],ell_dist(e,v).mean(),np.sqrt((ell_dist(e,v)**2).mean())) for k,v in arcs.items())
    print('%-40s cx %.2f cy %.2f a %.2f b %.2f th %.1f :: %s'%(nm,e['cx'],e['cy'],e['a'],e['b'],e['theta_deg'],s))
show('author free(shape-constrained)',ar)
for k,m in h['model_projected_ellipses']['fits'].items(): show('author 3D model '+k,m['ellipses']['wall_bottom_rim'])
shape=(aw['b']/aw['a'],aw['theta_deg'])
Q=np.vstack([arcs['right_lower'],arcs['bottom']])
e=refine(dict(cx=ar['cx'],cy=ar['cy'],a=ar['a'],b=ar['b'],theta_deg=ar['theta_deg']),Q,fix_shape=shape); show('mine: w/o scar arc, shape=silhouette',e)
print('   sigma (cx,cy,a):',np.round(e['sigma'],2))
res['wall_bottom_rim_no_scar_shape_sil']=e
sf=res['recess_floor_edge']; shape2=(sf['b']/sf['a'],sf['theta_deg'])
e2=refine(dict(cx=ar['cx'],cy=ar['cy'],a=ar['a'],b=ar['b'],theta_deg=ar['theta_deg']),Q,fix_shape=shape2); show('mine: w/o scar arc, shape=recess floor',e2)
# with all three
Q3=np.vstack(list(arcs.values()))
e3=refine(dict(cx=ar['cx'],cy=ar['cy'],a=ar['a'],b=ar['b'],theta_deg=ar['theta_deg']),Q3,fix_shape=shape); show('mine: all 3 arcs, shape=silhouette',e3)
# axis-constrained: centre on the line through floor centre along the author's projected -Z direction (63 deg, range 61..66): 2 params (s, a)
from scipy.optimize import least_squares
c0=np.array([sf['cx'],sf['cy']])
for axdeg in (61.05,62.7,66.25):
    dvec=np.array([np.cos(np.deg2rad(axdeg)),np.sin(np.deg2rad(axdeg))])
    for nm,QQ in (('no scar',Q),('all',Q3)):
        f=lambda p: ell_dist(dict(cx=c0[0]+p[0]*dvec[0],cy=c0[1]+p[0]*dvec[1],a=p[1],b=p[1]*shape2[0],theta_deg=shape2[1]),QQ)
        r=least_squares(f,[30,140],loss='soft_l1',f_scale=0.5)
        ee=dict(cx=c0[0]+r.x[0]*dvec[0],cy=c0[1]+r.x[0]*dvec[1],a=r.x[1],b=r.x[1]*shape2[0],theta_deg=shape2[1])
        show('axis-constrained %.1f deg, %s: shift %.1f px'%(axdeg,nm,r.x[0]),ee)
        if axdeg==62.7 and nm=='no scar': res['wall_bottom_rim_axis_constrained_no_scar']=dict(ee,shift_px=float(r.x[0]))
json.dump(res,open(D+'verify_ell_fits.json','w'),indent=1)

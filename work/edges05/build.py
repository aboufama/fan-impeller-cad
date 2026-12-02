# define seeds for every accepted interior edge, snap them, save edges_work.pkl
from snaplib import *
import json, pickle
hub=json.load(open(SCENE+'hub.json')); bl=json.load(open(SCENE+'blades.json'))
EF={f['name']:f for f in hub['features']}
far=EF['wall_silhouette_far']
C=np.array(json.load(open(SCENE+'contour_fan.json'))['points'],float)
J={b['index']:b.get('junctions') for b in bl['blades']}
def jp(b,side): return (J[b][side]['u'],J[b][side]['v'])
E=[]   # list of dict(name, cls, blade, seed, mode, sig, w, pol, near, conf, desc, ...)
def add(name,cls,blade,seed,mode='step',sig=1.0,w=2.5,pol=None,near=None,conf=0.7,desc='',smooth=3.0,**kw):
    E.append(dict(name=name,cls=cls,blade=blade,seed=np.asarray(seed,float),mode=mode,sig=sig,w=w,pol=pol,near=near,conf=conf,desc=desc,smooth=smooth,**kw))

# ---- b. hub outline over far-side blades (seed = fitted far silhouette ellipse) -------------
# travel direction: clockwise on screen (same as contour) -> hub interior is on the RIGHT (+n)
HUBSEEDS=[(0,ellipse_arc(far,jp(0,'ccw_side'),jp(0,'cw_side'))),(5,ellipse_arc(far,jp(5,'ccw_side'),jp(5,'cw_side'))),(1,ellipse_arc(far,jp(1,'ccw_side'),(620.5,374.9)))]
def hub_outline_runs(seed,sig=0.8,w=1.6,gthr=1.5,minlen=6):
    """occluding outline of the hub over a blade: sharp step within +-w px of the far-silhouette ellipse.
    The rounded shoulder darkens gradually (about 1 L/px over 4-6 px) toward its outline; that ramp is NOT the edge,
    so only steps steeper than gthr (L/px, after Gaussian sigma) are accepted. Returns a list of runs."""
    from scipy import ndimage as ndi
    I=Ls(sig); P=resample(seed,1.0); N=normals(P)          # +n = toward the hub centre
    ds=np.arange(-w-1.0,w+1.0001,0.1)
    prof=ndi.map_coordinates(I,[P[:,None,1]+ds[None,:]*N[:,None,1],P[:,None,0]+ds[None,:]*N[:,None,0]],order=3,mode='nearest')
    prof=ndi.uniform_filter1d(prof,5,axis=0,mode='nearest')
    g=np.gradient(prof,ds,axis=1); sel=np.nonzero(np.abs(ds)<=w+1e-9)[0]
    k=sel[np.argmax(np.abs(g[:,sel]),axis=1)]; r=np.arange(len(P)); gv=g[r,k]
    interior=(k>sel[0])&(k<sel[-1])
    a,b,c=np.abs(g[r,k-1]),np.abs(g[r,k]),np.abs(g[r,np.minimum(k+1,len(ds)-1)]); den=a+c-2*b
    off=ds[k]+0.1*np.clip(np.where(np.abs(den)>1e-12,0.5*(a-c)/den,0),-1,1)
    valid=interior&(np.abs(gv)>=gthr)
    valid[:3]=False; valid[-3:]=False            # junctions with the bench outline contaminate the gradient
    valid=ndi.binary_closing(valid,np.ones(3)); valid=ndi.binary_opening(valid,np.ones(minlen)); valid[:3]=False; valid[-3:]=False
    lab_,n=ndi.label(valid); runs=[]
    for q in range(1,n+1):
        idx=np.nonzero(lab_==q)[0]
        o=off[idx]; os_=ndi.gaussian_filter1d(ndi.median_filter(o,size=5,mode='nearest'),2.0,mode='nearest')
        Q=P[idx]+os_[:,None]*N[idx]
        sm=lambda d: ndi.map_coordinates(Ls(0.7),[Q[:,1]+d*N[idx,1],Q[:,0]+d*N[idx,0]],order=1,mode='nearest')
        res=o-os_
        runs.append(dict(P=Q,Praw=P[idx]+o[:,None]*N[idx],sigma=float(1.4826*np.median(np.abs(res-np.median(res)))),contrast=sm(2.0)-sm(-2.0),strength=gv[idx],res=res,
                         side_right_minus_left=sm(2.5)-sm(-2.5),offset_from_ellipse_px=os_,grad_L_per_px=gv[idx]))
    return runs,dict(n_seed=len(P),n_valid=int(valid.sum()),seed=P,valid=valid)
# ---- c. root line of blade 4 --------------------------------------------------------------
add('root_line_blade4','root_line',4,[(411.5,591.5),(420,598),(430,604.5),(440,609.5),(447,612.3),(456,614.8),(465,617.2),(473,619.3),(481.5,620.8)],'valley',1.0,2.0,None,
    near='left (-n) = hub wall above the line; right = blade 4 upper face',conf=0.7,
    desc='Dark crease where the upper face of blade 4 meets the hub wall, from the cw junction with the hub outline to the ccw root corner of the blade. Traced as the centre of the dark line; for u > 465 the crease has no distinct minimum and the wall-to-blade brightness step lies about 1 px further toward the blade (down-screen).')
# ---- f. patch at blade-4 ccw root end and wall features -------------------------------------
add('patch_b4_top','other',4,[(455.5,609.5),(462,610.3),(470,611.2),(476,611.8),(481,612.3)],'valley',1.0,1.5,None,conf=0.5,
    desc='Upper outline (thin dark line) of the grey patch on the wall directly above the ccw end of the blade-4 root line.')
add('patch_b4_right_end','other',4,[(482.2,613.2),(482.6,616.5),(482.6,620.0)],'step',0.8,1.5,None,conf=0.5,smooth=1.5,
    desc='Rounded right end of the grey patch above the blade-4 root: lighter patch on the left, dark lower wall band on the right.')
add('wall_line_right_of_b4','other',4,[(484.0,621.2),(488,621.2),(493,621.3),(497,621.3)],'ridge',0.8,1.5,None,conf=0.45,smooth=1.5,
    desc='Upper boundary of the darker rectangular patch at the bottom of the wall next to the blade-4 ccw root corner: a 3-6 L step (lighter wall above, darker patch below) with a thin bright overshoot, traced on the overshoot (the step itself is ~0.5 px lower). Ambiguous: moulded patch outline or the upper edge of the shadow cast by the blade-4 root corner.')
add('wall_tick_right_of_b4','other',4,[(498.0,620.3),(500.5,622.5),(503.0,625.0),(505.8,628.0)],'valley',0.8,1.5,None,conf=0.5,smooth=1.5,
    desc='Short dark tick on the lower wall ~20 px ccw of the blade-4 ccw root corner, closing the patch outlined by wall_line_right_of_b4.')
add('blade4_edge_over_wall','blade_over_hub',4,[(481.9,621.5),(481.6,622.0),(480.8,624.0),(479.9,626.0),(479.3,628.0)],'step',0.8,1.2,+1,conf=0.6,smooth=1.5,
    near='left... blade 4 (ccw raised edge) on the left of the downward travel is +n? see side field',
    desc='ccw (raised) edge of blade 4 between its root corner and its crossing of the wall bottom-rim line: blade (bright, L 80-85) against the shaded lower wall (L 47-50); continues the fan contour upward from the junction (479.9,628.2).')
# ---- g. stub of blade 3 ------------------------------------------------------------------------
# seed: hand-checked points along the inner outline of the stub band (independent of auto-chain ids)
s3=[(616.7,563.9),(612.9,569.8),(608.9,575.5),(604.9,581.2),(600.5,586.6),(595.8,591.8),(591.0,596.8),(585.8,601.5),(580.4,605.8),(575.0,610.2),(569.2,614.1),(563.4,618.0),(557.5,621.6),(551.3,624.8),(545.7,628.9)]
add('stub3_band_inner','cut_scar',3,s3,'step',0.8,2.0,None,conf=0.75,
    near=None,desc='Inner (hub-side) outline of the bright stub band of removed blade 3 = line where the upper face of the remaining blade root meets the hub wall (root line of blade 3), from the inner corner of its square ccw end to the cw end of the band.',also='root_line')
add('stub3_square_end','cut_scar',3,[(616.4,563.9),(619.5,566.6),(622.5,569.3),(625.4,572.0)],'step',0.8,1.5,None,conf=0.7,smooth=1.5,
    desc='Square ccw end of the blade-3 stub band (bright stub on the lower-left, grey wall patch on the upper-right).')
add('patch_b3_left','other',3,[(616.6,563.6),(627.5,549.9)],'fixed',1.0,1.5,None,conf=0.25,smooth=1.5,sigma_fixed=1.5,
    desc='Faint left outline of the grey parallelogram patch on the wall between the stub-3 square end and the tick.')
add('wall_tick_b3','other',3,[(627.6,550.0),(629.0,553.0),(630.3,556.0),(631.4,558.7)],'valley',0.8,1.5,None,conf=0.6,smooth=1.5,
    desc='Short dark tick on the lower wall ~14 px ccw of the stub-3 square end (hub.json outline_patches_on_wall[0]); the light scar strip of blade 2 ends on it.')
# ---- g. scar of blade 2 ------------------------------------------------------------------------
# ---- e. rim bands along the raised (ccw) blade edges ---------------------------------------------
from scipy import ndimage as _ndi
_m=np.load('rim_meas.npy'); _z=np.load('rim_profiles.npz'); _Nin=_z['Nin']
def rimseed(i0,i1):
    idx=np.arange(i0,i1+1); d=_m[idx,3].copy()
    d=_ndi.gaussian_filter1d(_ndi.median_filter(d,size=21,mode='nearest'),6,mode='nearest')
    return C[idx]+d[:,None]*_Nin[idx]
for b,(i0,i1),cf in [(1,(300,432),0.5),(4,(1414,1566),0.55),(5,(2098,2288),0.6),(0,(2724,2852),0.6),(0,(2882,2966),0.4)]:
    add('rim_band_blade%d_%d'%(b,i0),'rim_face',b,rimseed(i0,i1),'step',1.0,2.0,-1,conf=cf,smooth=5.0,contour_range=[i0,i1],
        near='the band (left of travel, toward the silhouette) and the blade face (right) belong to the same blade',
        desc='Inner boundary of the bright narrow band that runs along the counter-clockwise (raised) edge of blade %d just inside the silhouette (contour index %d..%d); band = edge face / rounded rim of the blade catching the light.'%(b,i0,i1))
pickle.dump(E,open('seeds.pkl','wb'))
out=[]; hubinfo={}
for b,seed in HUBSEEDS:
    runs,info=hub_outline_runs(seed); hubinfo[b]=info
    for q,r in enumerate(runs):
        pol='blade darker than hub' if np.median(r['grad_L_per_px'])>0 else 'blade brighter than the limb-darkened hub edge'
        e=dict(name='hub_over_blade%d_%s'%(b,'abcdefgh'[q]),cls='hub_over_blade',blade=b,seed=seed,mode='step',sig=0.8,w=1.6,pol=None,conf=float(np.clip(0.45+0.1*np.median(np.abs(r['grad_L_per_px'])),0.5,0.85)),smooth=2.0,
               near='hub (on the RIGHT of travel, toward the hub centre); the blade upper face passes behind it',
               desc='Occluding outline of the hub shoulder (top of the far-side wall) seen against the upper face of blade %d: sharp brightness step within 1.6 px of the far-silhouette ellipse of hub.json (%s); only the part where the step is steeper than 1.5 L/px.'%(b,pol),
               polarity=pol,offset_from_hub_json_ellipse_px_mean=float(np.mean(r['offset_from_ellipse_px'])),grad_L_per_px_median=float(np.median(np.abs(r['grad_L_per_px']))))
        e.update(r); out.append(e)
        print('%-24s n=%4d sigma=%.2f contrast=%6.2f  |g|=%.2f  mean offset from ellipse (+ = toward hub) %.2f px  (%.0f,%.0f)->(%.0f,%.0f)'%(e['name'],len(e['P']),e['sigma'],np.median(e['contrast']),e['grad_L_per_px_median'],e['offset_from_hub_json_ellipse_px_mean'],*e['P'][0],*e['P'][-1]))
    print('   blade %d: %d of %d px of the hub outline over the blade have a measurable step'%(b,info['n_valid'],info['n_seed']))
pickle.dump({b:dict(n_seed=i['n_seed'],n_valid=i['n_valid'],seed=i['seed'],valid=i['valid']) for b,i in hubinfo.items()},open('hubinfo.pkl','wb'))
for e in E:
    if e['mode']=='fixed':
        P=resample(e['seed']); N=normals(P)
        from scipy import ndimage as ndi
        sm=lambda d: ndi.map_coordinates(Ls(0.7),[P[:,1]+d*N[:,1],P[:,0]+d*N[:,0]],order=1,mode='nearest')
        r=dict(P=P,Praw=P,sigma=e.get('sigma_fixed',1.5),contrast=sm(2.0)-sm(-2.0),strength=np.zeros(len(P)),res=np.zeros(len(P)),side_right_minus_left=sm(2.5)-sm(-2.5))
    else:
        r=snap(e['seed'],e['mode'],e['sig'],e['w'],e['pol'],e['smooth'])
    e.update(r); out.append(e)
    print('%-24s n=%4d sigma=%.2f contrast=%6.2f  R-L=%6.2f'%(e['name'],len(e['P']),e['sigma'],np.median(e['contrast']),np.median(e['side_right_minus_left'])))
pickle.dump(out,open('edges_work.pkl','wb'))

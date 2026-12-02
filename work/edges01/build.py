# Final assembly: traces all accepted interior edges of photo 01, writes edges.json, edge_map.png,
# overlay tiles and the full overlay.  All scene01 inputs are loaded fresh at run time.
import sys, time; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import pickle

img = load_img(); L = load_L(img); m = load_mask(); H,W = m.shape
er = cv2.erode((m>0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0
C = np.array(json.load(open(SC+'/contour_fan.json')),float); nC=len(C)
hub = json.load(open(SC+'/hub.json')); blades = json.load(open(SC+'/blades.json'))
hubpts = np.load(SC+'/hub_edges.npz')
Ls = ndi.gaussian_filter(L, 0.7)
NOISE_L = 0.5     # approx. JPEG/sensor noise of L in the white plastic

def ell_pts(E, t):
    th = np.deg2rad(E['theta_deg']); c,s = np.cos(th),np.sin(th)
    x = E['a']*np.cos(t); y = E['b']*np.sin(t)
    return np.stack([E['cx']+c*x-s*y, E['cy']+s*x+c*y],1)
EW = [f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
# --- hub OUTLINE ellipse: fitted to points that are certainly on the occluding outline of the hub:
#     (1) hub-against-bench silhouette points of the fan contour in the gaps 4/5 (v<625), 5/0, 0/1
#     (2) the sharp step edge lit hub / deeply shadowed blade 1 on the right flank (v 553..613)
#     (3) the far outline against blade 0 (traced with the ellipse of (1)+(2) as guide)
import ellfit
G = blades['gaps']
g45 = C[G['between_4_and_5'][0]+3:G['between_4_and_5'][1]-2]; g50 = C[G['between_5_and_0'][0]+3:G['between_5_and_0'][1]-2]; g01 = C[G['between_0_and_1'][0]+3:G['between_0_and_1'][1]-2]
gap_pts = np.vstack([g45[g45[:,1]<625], g50, g01])
_pw = [EW['cx'],EW['cy'],EW['a'],EW['b'],np.deg2rad(EW['theta_deg'])]
ES = None
def arc(p0,p1,E=None):
    E = ES if E is None else E
    t = np.linspace(0,2*np.pi,7200,endpoint=False); q = ell_pts(E,t)
    t0 = t[np.argmin(np.hypot(q[:,0]-p0[0], q[:,1]-p0[1]))]; t1 = t[np.argmin(np.hypot(q[:,0]-p1[0], q[:,1]-p1[1]))]
    if t1<t0: t1+=2*np.pi
    return ell_pts(E, np.linspace(t0,t1,int((t1-t0)*E['a'])+2))
def as_E(p): return dict(cx=float(p[0]),cy=float(p[1]),a=float(p[2]),b=float(p[3]),theta_deg=float(np.rad2deg(p[4])))
_q = ell_pts(EW, np.linspace(0,2*np.pi,7200,endpoint=False)); _g = _q[(_q[:,0]>590)&(_q[:,1]>550)&(_q[:,1]<616)]; _g = _g[np.argsort(_g[:,1])]
RS = trace(L, _g, 'edge', 2.5, 1.0, sign=0, lam=2.0)['pts'][3:-3]          # right-flank step edge
_J = {b_['index']:b_['junctions'] for b_ in blades['blades']}
pA = ellfit.fit(np.vstack([gap_pts,RS]), [481,597.5,135.5,122,np.deg2rad(-4)])
B0 = trace(L, arc((_J[0]['ccw_side']['u'],_J[0]['ccw_side']['v']), (_J[0]['cw_side']['u'],_J[0]['cw_side']['v']), as_E(pA)), 'edge', 2.0, 1.0, 0, lam=2.0, prior=0.5)['pts'][2:-2]
sil_pts = np.vstack([gap_pts, B0, RS])
ps = ellfit.fit(sil_pts, pA)
ES = as_E(ps)
ES_rms = float(np.sqrt(np.mean(ellfit.ell_dist(ps,sil_pts)**2)))
ES_res = {k: round(float(np.sqrt(np.mean(ellfit.ell_dist(ps,v)**2))),2) for k,v in dict(bench_gaps=gap_pts, far_outline_blade0=B0, right_flank_step=RS).items()}
print('outline ellipse', {k:round(v,2) for k,v in ES.items()}, 'rms', round(ES_rms,3), 'n', len(sil_pts), ES_res)
def respace(p, step=1.0):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    n = max(2,int(round(d[-1]/step))+1); t = np.linspace(0,d[-1],n)
    return np.stack([np.interp(t,d,p[:,0]), np.interp(t,d,p[:,1])],1)
def runs(ok, minlen=8, bridge=3):
    ok = ok.copy()
    # bridge short gaps
    i=0; n=len(ok)
    while i<n:
        if not ok[i]:
            j=i
            while j<n and not ok[j]: j+=1
            if i>0 and j<n and j-i<=bridge: ok[i:j]=True
            i=j
        else: i+=1
    out=[]; i=0
    while i<n:
        if ok[i]:
            j=i
            while j<n and ok[j]: j+=1
            if j-i>=minlen: out.append((i,j))
            i=j
        else: i+=1
    return out

POLY=[]
def finish(name, cls, blade, pts, mode, score, d, nearer, conf, sig_floor, notes, extra=None, kind_sign=None):
    pts = respace(pts); n = normals(pts)
    if mode=='edge':
        c = contrast_edge(L, pts, n); contrast = float(np.mean(c)); grad = float(np.median(score))
        loc = NOISE_L/max(grad,1e-3)
    else:
        c = contrast_line(L, pts, n); contrast = float(np.mean(c)); grad=float(np.median(score))
        loc = 0.5*NOISE_L/max(abs(contrast),1e-3)*2.0
    rough = roughness(d) if d is not None else 0.3
    sigma = float(max(sig_floor, np.hypot(rough, min(loc,3.0))))
    nearer_dir = None
    if nearer in ('+n','-n'):
        v = n.mean(0)*(1 if nearer=='+n' else -1); v/=np.linalg.norm(v)+1e-12; nearer_dir=[round(float(v[0]),3),round(float(v[1]),3)]
    P = dict(name=name, **{'class':cls}, blade=blade, n_points=len(pts), length_px=round(float(np.sum(np.linalg.norm(np.diff(pts,axis=0),axis=1))),1),
             points=[[round(float(x),2),round(float(y),2)] for x,y in pts],
             trace_mode={'edge':'step edge (gradient maximum along normal, DP-linked)','dark':'thin dark line (valley of 2nd derivative)','bright':'thin bright line (ridge of 2nd derivative)'}[mode],
             nearer_side=nearer, nearer_side_dir_uv=nearer_dir,
             normal_convention='+n = polyline tangent rotated from +u toward +v (clockwise on screen)',
             contrast_L=round(abs(contrast),2), contrast_signed_L=round(contrast,2),
             contrast_note=('mean L(+n side, 2 px) - L(-n side, 2 px); L in 0..100' if mode=='edge' else 'mean L(on line) - mean L(2.5 px either side); negative = dark line'),
             gradient_or_curvature_median=round(grad,2), roughness_px=round(rough,2),
             confidence=conf, sigma_px=round(sigma,2), notes=notes)
    if extra: P.update(extra)
    P['_pts']=pts
    POLY.append(P); return P

def feat(name, cls, blade, guide, mode, hw, sigma, sign, nearer, conf, sig_floor, notes, trim=(0,0), lam=1.0, pre=False, extra=None, prior=0.0):
    r = trace(L, guide, mode, hw, sigma, sign, lam=lam, pre_resampled=pre, prior=prior)
    a,b = trim; sl = slice(a, len(r['pts'])-b)
    lim = int(r['at_limit'][sl].sum())
    if lim: print('  WARNING', name, 'points at search limit:', lim)
    return finish(name, cls, blade, r['pts'][sl], mode, r['score'][sl], r['d'][sl], nearer, conf, sig_floor, notes, extra)

J = {b['index']:b['junctions'] for b in blades['blades']}
def jp(b,side): return (J[b][side]['u'], J[b][side]['v'])

# ---------------- b. hub outline seen against the far-side blades (clockwise on screen => +n points to the hub centre)
SILNOTE = ' Guide: hub outline ellipse (cx %.2f cy %.2f a %.2f b %.2f theta %.2f deg) fitted to bench-gap silhouette points, the far outline and the right-flank step edge (rms %.2f px).'%(ES['cx'],ES['cy'],ES['a'],ES['b'],ES['theta_deg'],ES_rms)
feat('hub_over_blade_5','hub_over_blade',5, arc(jp(5,'ccw_side'), jp(5,'cw_side')), 'edge',1.5,1.0,0,'+n',0.7,0.8,
     'occluding outline of the hub (shoulder) against the upper surface of blade 5. The hub carries a 2-5 px wide darker band (steep outer zone of the rounded shoulder, turned away from the light) INSIDE this outline; the STRONGER luminance edge at the inner side of that band (hub.json wall_silhouette_far on this flank) is a shading terminator, not the outline. Contrast across the true outline is weak (dark speckled blade root below v~550, light blade above); snapped within +-1.5 px of the guide.'+SILNOTE, trim=(2,2), lam=2.0, prior=1.0)
feat('hub_over_blade_0','hub_over_blade',0, arc(jp(0,'ccw_side'), jp(0,'cw_side')), 'edge',2.0,1.0,0,'+n',0.9,0.4,
     'hub shoulder silhouette occluding blade 0 (far side); between the two bench gaps 5/0 and 0/1. Crisp: bright blade above, ~2 px dark limb line of the hub directly below the outline.'+SILNOTE, trim=(2,2), lam=2.0, prior=0.5)
g1 = arc(jp(1,'ccw_side'), (614.0,619.0)); k1 = int(np.argmin(np.abs(g1[:,1]-519.0))); k2 = int(np.argmin(np.abs(g1[:,1]-552.0)))
feat('hub_over_blade_1_upper','hub_over_blade',1, g1[:k1+1], 'edge',1.2,1.0,0,'+n',0.75,0.6,
     'occluding outline of the hub against blade 1 just below the bench gap 0/1: single step, bright blade outside.'+SILNOTE, trim=(2,0), lam=2.0, prior=1.0)
P = finish('hub_over_blade_1_mid_interpolated','hub_over_blade',1, g1[k1:k2+1], 'edge', np.full(k2-k1+1,0.5), None, '+n', 0.45, 1.2,
     'INTERPOLATED (outline ellipse, not snapped): along this stretch a 2-3 px wide dark line runs beside the outline; at its upper end the dark line is the limb shading of the hub (outline = its outer flank), at its lower end it is the shadow on blade 1 (outline = its inner flank). The outline crosses the dark line obliquely somewhere in between; the ellipse passes through it.'+SILNOTE)
P['inferred']=True
feat('hub_over_blade_1_lower','hub_over_blade',1, g1[k2:], 'edge',1.5,1.0,+1,'+n',0.75,0.6,
     'hub right limb (lit shoulder and wall, bright) against the deeply shadowed low-edge region of blade 1: sharp step edge, ends where the limb meets the high edge of blade 2. The verifier 3D hub model (hub.json model_projected_ellipses, shoulder_tangent_on_wall) predicts the limb 0.5-0.8 px outside this edge; a faint possibility remains that a dark limb band (as on the left flank) hides in the shadow, which would put the outline up to 3 px further out.'+SILNOTE, trim=(0,3), lam=2.0, prior=0.5)
# shading terminator along the LEFT flank (distractor): strongest luminance edge near the hub.json ellipse
EXTRA_DIS=[]
r = trace(L, arc(jp(5,'ccw_side'),jp(5,'cw_side'),EW), 'edge', 3.0, 1.0, 0, lam=1.0)
EXTRA_DIS.append(dict(kind='shading_terminator_on_hub_shoulder', description='strongest luminance edge on the hub LEFT flank beside blade 5: inner boundary of the dark band of the shoulder (shading terminator), up to 5 px INSIDE the occluding outline; this is what hub.json wall_silhouette_far follows on the left flank',
                      polyline=[[round(float(x),1),round(float(y),1)] for x,y in r['pts'][2:-2]], bbox_uv=None))
pickle.dump(dict(EXTRA_DIS=EXTRA_DIS, ES=ES, ES_rms=ES_rms, ES_res=ES_res, n_sil=len(sil_pts)), open(OUT+'/extra.pkl','wb'))
# ---------------- d. blade over blade
feat('blade2_high_edge_over_blade1','blade_over_blade',[2,1], [(615.0,623.3),(620,623.2),(627,623.5),(635.5,623.4)], 'edge',2.0,0.8,+1,'+n',0.7,0.5,
     'outer (silhouette-side) line of the rim band of the high (ccw) edge of blade 2, seen against the shadowed lower surface region of blade 1 (its low edge) between the hub limb and the point where the bench wedge opens (~u 627-636). Blade 2 is the nearer surface. From u~627 a <1.5 px sliver of bench separates the blades.')
# ---------------- a. blade over hub (only blade 3 has a measurable one)
feat('blade3_high_edge_over_wall','blade_over_hub',3, [jp(3,'ccw_side'),(535,728),(533.0,721.0)], 'edge',2.0,0.8,0,'-n',0.75,0.5,
     'high (ccw, screen-right) edge of blade 3 where it rises in front of the near hub wall: from the silhouette junction at the wall bottom rim up to the high-edge root corner. The wall behind it carries the outlined patch.', trim=(0,0))
# ---------------- c. root lines
feat('root_line_2','root_line',2, [(613.5,627),(611,640),(608,652),(603,665),(597,679),(589,694),(581,706),(575.0,714.5)], 'dark',2.5,1.2,0,None,0.6,1.2,
     'thin dark crease where the upper surface of blade 2 meets the right/near-right hub wall; a thin bright streak (fillet highlight or flash) runs parallel ~1.7 px on the wall side; a soft dark cast-shadow band lies on the blade side (distractor). Junction of an ideal sharp model edge expected between crease and streak, i.e. 0..2 px toward the wall.',
     extra=dict(end_points=dict(high_edge_end=[613.5,626.0], low_edge_end=[J[2]['cw_side']['u'],J[2]['cw_side']['v']], uncertainty_px=2.0),
                fillet=dict(visible=True, kind='small fillet / corner band (bright streak + dark crease)', width_px=3.5, width_px_uncertainty=1.0)))
feat('root_line_3','root_line',3, [(447,743.5),(460,744.5),(475,743),(485,740),(495,736),(505,731.5),(515,728),(525,723.5),(532.3,720.6)], 'edge',3.0,1.0,+1,None,0.65,1.0,
     'boundary between the shaded near wall (above) and the lit upper surface of blade 3 (below): the root runs along the foot of the near wall and climbs to the right. Left 25 px lie in a dark dirt/ink/shadow crevice (the trace follows its lower flank; true junction 0..3 px higher there). A black ink dot at (497.5,740) lies 2 px below the line.',
     extra=dict(end_points=dict(low_edge_end=[J[3]['cw_side']['u'],J[3]['cw_side']['v']], high_edge_end=[532.5,720.5], uncertainty_px=2.0),
                fillet=dict(visible=False, kind='no fillet band resolved; transition 2-3 px wide (<1 mm)', width_px=2.5, width_px_uncertainty=1.0)))
feat('root_line_4','root_line',4, [(359.0,662.0),(362.0,669.5),(365.3,675.6),(369.1,680.0),(372.4,683.6),(376.0,687.3),(379.9,691.1),(383.5,693.9),(387.2,697.0),(391,700.3),(395.5,703.3)], 'bright',2.0,1.0,0,None,0.55,1.5,
     'thin bright streak (1.5 px wide, +3..4 L) marking the junction of the upper surface of blade 4 with the left/near-left wall; the associated dark crease band is diffuse and lies 1.5-3 px on the blade side (+n side... see offset field). Above (363,672) the streak fades: the first ~12 px toward the limb junction are guided by the faint dark band only.',
     extra=dict(end_points=dict(low_edge_end=[J[4]['cw_side']['u'],J[4]['cw_side']['v']], high_edge_end=[396.3,703.8], uncertainty_px=2.5),
                expected_true_junction_offset_px=dict(direction='toward blade 4 surface (screen lower-left)', range=[0.0,3.0]),
                fillet=dict(visible=True, kind='small fillet / corner band (bright streak + diffuse dark band)', width_px=4.0, width_px_uncertainty=1.5)))
# ---------------- f. outlined patches on the wall beside the high-edge roots
feat('patch3_top','other',3, [(533.0,720.6),(539,716),(544.6,712.0)], 'dark',1.5,0.9,0,None,0.7,0.7,
     'upper outline of the tan patch on the wall beside the high-edge root of blade 3: runs from the high-edge root corner of blade 3 up-right to the patch corner (545.5,711.5)')
feat('patch3_right','other',3, [(546,712),(547.5,718),(549,723),(550.2,727.3)], 'dark',2.0,1.0,0,None,0.55,0.8,
     'right outline of the same patch, from the corner (545.5,711.5) down to the wall bottom rim; faint in its lower third')
feat('patch4_outline','other',4, [(397.5,703.8),(402,705.0),(406,707.2),(409,709.5),(411.2,712),(413,716.5),(414.8,721.5),(416.6,726.5),(417.6,728.6)], 'dark',1.5,0.8,0,None,0.7,0.7,
     'curved outline of the tan patch on the wall beside the high-edge root of blade 4: from the high-edge root corner of blade 4 to the wall bottom rim at the contour kink (418.4,728.1)')

# ---------------- e. rim-face bands (inner boundary traced at constant search band inside the silhouette)
Cs = ndi.gaussian_filter1d(C, 2, axis=0, mode='wrap')
T = np.roll(Cs,-1,0)-np.roll(Cs,1,0); T/= np.linalg.norm(T,axis=1,keepdims=True)
Nc = np.stack([-T[:,1],T[:,0]],1)
treeC = cKDTree(C)
INK_R = 3
er3 = cv2.erode((m>0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))>0
INKMASK = (Ls < 62) & er3            # marker ink / dark dirt inside the fan (the dark bench outside the outline is excluded)
def ink_near(p, r=None):
    r = INK_R if r is None else r
    dil = cv2.dilate(INKMASK.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
    return samp(dil.astype(np.float32), p, order=0) > 0
RIM_INFO = {}
def rim(blade, lo, hi, d0, hw=3.5, min_grad=0.6, conf=0.7, note='', weak=True):
    idx = np.arange(lo,hi)%nC
    d0 = np.broadcast_to(np.asarray(d0,float), (len(idx),))
    guide = Cs[idx]+d0[:,None]*Nc[idx]
    r = trace(L, guide, 'edge', hw, 1.0, sign=-1, lam=2.0, pre_resampled=True)
    clean = ~ink_near(r['pts']) & ~r['at_limit']
    ok = (r['score']>=min_grad) & clean
    segs = [(a,b,conf,'') for a,b in runs(ok, minlen=12, bridge=3)]
    if weak:
        taken = np.zeros(len(idx),bool)
        for a,b,_,_ in segs: taken[a:b]=True
        okw = (r['score']>=0.3) & clean & ~taken
        segs += [(a,b,0.35,'_weak') for a,b in runs(okw, minlen=15, bridge=2)]
    segs.sort()
    out=[]; k=0
    for (a,b,cf,sfx) in segs:
        pts = r['pts'][a:b]
        nn = normals(respace(pts)); cs = float(np.mean(contrast_edge(L, respace(pts), nn)))
        if cs > (-0.8 if sfx=='' else -0.3): continue          # band must be brighter than the blade surface inside it
        nm = 'rim_face_inner_%d%s%s'%(blade, chr(97+k), sfx); k+=1
        P = finish(nm, 'rim_face', blade, pts, 'edge', r['score'][a:b], r['d'][a:b], None, cf, 0.6 if sfx=='' else 1.0,
                   'inner boundary of the narrow band along the ccw (high) rim of blade %d: step from the band down to the blade top surface (taken at the gradient maximum on the inner flank of the bright arris line; the arris ridge itself lies ~0.7 px further out). The outer boundary of the band is the fan silhouette (contour_fan.json indices %d..%d). %s%s'%(blade, idx[a], idx[b-1], note, ' WEAK continuation (gradient 0.3-0.6 L/px): band barely distinguishable from the blade tone.' if sfx else ''))
        pp = P['_pts']; w = treeC.query(pp)[0]
        P['band_width_px'] = [round(float(x),2) for x in w]
        P['band_width_px_stats'] = dict(mean=round(float(w.mean()),2), min=round(float(w.min()),2), max=round(float(w.max()),2), start=round(float(np.median(w[:10])),2), end=round(float(np.median(w[-10:])),2))
        P['band_brightness_minus_blade_L'] = round(float(np.mean(samp(Ls, pp-2.0*normals(pp)) - samp(Ls, pp+2.5*normals(pp)))),2)
        P['contour_index_range'] = [int(idx[a]), int(idx[b-1])]
        P['rim_side'] = 'ccw (high) edge'
        P['band_side'] = '-n (the band lies between this polyline and the fan silhouette); crease between two faces of the same blade, no occlusion'
        out.append(P)
    RIM_INFO[blade] = out
    return out
rim(4, 392, 640, 5.5, conf=0.8, note='Clear uniformly bright band (edge face of the blade thickness) ~6-6.7 px wide near the root; fades into the blade tone beyond contour index ~520.')
rim(5, 1027, 1215, 5.5, conf=0.6, note='Band slightly brighter/bluer than the blade, bounded by a bright arris line.')
rim(0, 1569, 1700, 6.5, conf=0.6, note='Band has the same tone as the blade; its inner boundary is a 1.5 px wide bright arris line parallel to the edge (not the broad specular streak further in).')
i2 = np.arange(2613,2806); d2 = np.interp(i2, [2613,2725,2745,2806], [6.0,6.0,8.0,8.0])
rim(2, 2613, 2806, d2, hw=3.0, conf=0.8, note='Clear bright band (edge face) along the upper-right rim, bounded by a bright arris line; it WIDENS from ~5.5 px at the root to ~8 px near (780,690), where the blade specular highlight touches it; the arris fades at about (789,706).')
INK_R = 4
rim(3, 3327, 3513+75, 5.5, conf=0.6, note="Band along the right rim and round the tip; interrupted by marker-ink smears (those stretches removed). Between the root and marker line 3 (v 735..815) the band is covered by ink smears and was not traced.")
INK_R = 3
for P in RIM_INFO[2]:
    if P['band_width_px_stats']['mean']>9.0:
        P['confidence']=0.4; P['sigma_px']=1.5; P['notes']+=' THIS SEGMENT lies at the specular hot spot: the traced flank is ~1.5 px inside the arris line (arris at ~8.3 px from the silhouette); biased inward.'
# extension of the blade-2 band between the hub and the start of the silhouette contour (seen against blade 1)
feat('rim_face_inner_2_root','rim_face',2, [(614.5,627.6),(620,627.6),(626,628.0),(632,628.6)], 'edge',2.0,0.8,-1,None,0.6,0.7,
     'continuation of the blade-2 rim band inner boundary from the start of the silhouette contour back to the hub wall (here the outer boundary of the band is blade2_high_edge_over_blade1, not the fan silhouette)',
     extra=dict(band_width_px_stats=dict(mean=4.5,note='distance to blade2_high_edge_over_blade1, approx.'), rim_side='ccw (high) edge', band_side='-n (toward smaller v)'))

# ---------------- g. marker lines on blade 3
ML = blades['blades'][3]['marker_lines']['lines']
g16 = derivs(L,1.6)['g']
for l in ML:
    cl = np.array(l['centre_line'],float)
    # extend the guide 10 px beyond each end along the local direction
    d0 = cl[0]-cl[min(5,len(cl)-1)]; d0/=np.linalg.norm(d0); d1 = cl[-1]-cl[-min(6,len(cl))]; d1/=np.linalg.norm(d1)
    guide = np.vstack([cl[0]+d0*np.arange(12,0,-2)[:,None], cl, cl[-1]+d1*np.arange(2,13,2)[:,None]])
    g = resample(guide, smooth=False); g = ndi.gaussian_filter1d(g, 2, axis=0, mode='nearest')
    r = trace(L, g, 'dark', 3.0, 1.6, 0, lam=1.5, pre_resampled=True)
    # ink present where the line is much darker than the plastic either side
    cdk = samp(g16, r['pts']) - 0.5*(samp(g16, r['pts']+5*r['n'])+samp(g16, r['pts']-5*r['n']))
    inside = samp(m.astype(np.float32), r['pts'], order=0)>0
    ok = (cdk < -12) & inside
    rr = runs(ok, minlen=20, bridge=6)
    a,b = rr[0][0], rr[-1][1]
    P = finish('marker_line_%d'%l['index'], 'marker_line', 3, r['pts'][a:b], 'dark', r['score'][a:b], r['d'][a:b], None, 0.9, 0.6,
               'centre line of hand-drawn marker line %d (1 = nearest the hub); NOT a geometric edge. Ends = where the ink stops (L contrast < 12).'%l['index'],
               extra=dict(ink_end_cw_side=[round(float(x),1) for x in r['pts'][a]], ink_end_ccw_side=[round(float(x),1) for x in r['pts'][b-1]],
                          end_uncertainty_px=2.0, line_width_px=round(float(np.median(2.355*np.sqrt(np.maximum(0.2, samp(g16,r['pts'][a:b])*0+1)))),1)))
    # stroke width: FWHM of the dark profile across the line
    Dw = np.arange(-6,6.01,0.25); pr = samp(Ls, r['pts'][a:b][:,None,:]+Dw[None,:,None]*r['n'][a:b][:,None,:])
    base = np.percentile(pr,90,axis=1,keepdims=True); mn = pr.min(1,keepdims=True); half = (pr < (base+mn)/2).sum(1)*0.25
    P['line_width_px'] = round(float(np.median(half)),1)
    if l['index'] in (4,5): P['notes'] += ' Drawn twice over its right half (two overlapping strokes, total width up to 6 px): centre uncertain by ~1.5 px there.'; P['sigma_px']=max(P['sigma_px'],1.2)

for P in POLY: print('%-30s %-16s n=%3d len=%6.1f contrast=%6.2f rough=%.2f sigma=%.2f conf=%.2f'%(P['name'],P['class'],P['n_points'],P['length_px'],P['contrast_signed_L'],P['roughness_px'],P['sigma_px'],P['confidence']), P.get('band_width_px_stats',''))
pickle.dump(POLY, open(OUT+'/poly.pkl','wb'))

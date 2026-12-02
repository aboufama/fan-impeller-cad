"""Build p07.json / p08.json from the final traces (p0X_trace.npz) + auxiliary measurements. Re-runnable; scene data loaded fresh."""
import sys, json, time, numpy as np
from scipy.interpolate import UnivariateSpline
from p07_p08_lib import *
from p07_p08_cutlen import cut_lengths
from p07_p08_faces import faces
from p07_p08_pass1 import CFG

def normalise(cen, n_out=50, noise_px=0.6):
    p0=cen[0]; p1=cen[-1]; ch=p1-p0; Lc=float(np.linalg.norm(ch)); ex=ch/Lc; ey=np.array([-ex[1],ex[0]])
    x=(cen-p0)@ex/Lc; y=(cen-p0)@ey/Lc
    i_dom=int(np.argmax(np.abs(y))); flip=1.0 if y[i_dom]>=0 else -1.0
    y=y*flip; ey=ey*flip
    assert np.all(np.diff(x)>0),'x not monotone'
    xs=np.linspace(0,1,n_out); ys=np.interp(xs,x,y)
    spl=UnivariateSpline(x,y,k=5,s=len(x)*(noise_px/Lc)**2)
    xx=np.linspace(0,1,801); yy=spl(xx); d1=spl.derivative(1)(xx); d2=spl.derivative(2)(xx); kap=d2/(1+d1**2)**1.5
    return dict(Lc=Lc,ex=ex,ey=ey,x=x,y=y,xs=xs,ys=ys,xx=xx,yy=yy,d1=d1,kap=kap)
def shape_stats(N, x_lo=0.03, x_hi=0.97, kthr_rel=0.08):
    xx,yy,d1,kap=N['xx'],N['yy'],N['d1'],N['kap']
    imax=int(np.argmax(yy)); imin=int(np.argmin(yy))
    m=(xx>=x_lo)&(xx<=x_hi)
    kthr=kthr_rel*np.max(np.abs(kap[m]))
    # sign changes of curvature between significant lobes (|kappa|>kthr); inflection = zero crossing between them
    sg=np.where(np.abs(kap)>kthr,np.sign(kap),0); idx=np.nonzero(m&(sg!=0))[0]
    infl=[]; lobes=[]
    prev=idx[0]; start=idx[0]
    for i in idx[1:]:
        if sg[i]!=sg[prev]:
            seg=np.arange(prev,i+1); j=seg[np.argmin(np.abs(kap[seg]))]; infl.append(float(xx[j]))
            lobes.append((float(xx[start]),float(xx[prev]),int(sg[prev]))); start=i
        prev=i
    lobes.append((float(xx[start]),float(xx[prev]),int(sg[prev])))
    ang=np.degrees(np.arctan(d1))
    # drop lobes that turn the tangent by less than 3 deg (noise / end effects) together with the inflection next to them
    keep=[abs(ang[np.argmin(np.abs(xx-b))]-ang[np.argmin(np.abs(xx-a))])>=3.0 for a,b,_ in lobes]
    L2=[]; I2=[]
    for k,(lb,kp) in enumerate(zip(lobes,keep)):
        if not kp: continue
        if L2 and L2[-1][2]==lb[2]: L2[-1]=(L2[-1][0],lb[1],lb[2])
        else:
            if L2: I2.append(0.5*(L2[-1][1]+lb[0]))
            L2.append(lb)
    # refine each kept inflection to the curvature zero between the two lobes
    infl=[]
    for (a0,b0,_),(a1,b1,_) in zip(L2[:-1],L2[1:]):
        seg=np.nonzero((xx>=b0)&(xx<=a1))[0]; infl.append(float(xx[seg[np.argmin(np.abs(kap[seg]))]]))
    lobes=L2
    def turning(a,b):   # total turning angle of the tangent over [a,b]
        ia=np.argmin(np.abs(xx-a)); ib=np.argmin(np.abs(xx-b)); return float(ang[ib]-ang[ia])
    return dict(max_camber=float(yy[imax]),x_max_camber=float(xx[imax]),min_camber=float(yy[imin]),x_min_camber=float(xx[imin]),
                end_slope_free_deg=float(ang[0]),end_slope_fingers_deg=float(ang[-1]),
                end_slope_free_deg_mean_x003_010=float(ang[(xx>=0.03)&(xx<=0.10)].mean()),
                end_slope_fingers_deg_mean_x090_097=float(ang[(xx>=0.90)&(xx<=0.97)].mean()),
                slope_at_inflections_deg=[float(ang[np.argmin(np.abs(xx-v))]) for v in infl],
                n_curvature_sign_changes=len(infl),inflection_x=[round(v,3) for v in infl],
                curvature_lobes=[dict(x_from=round(a,3),x_to=round(b,3),sign=('convex toward +y' if sgn<0 else 'concave toward +y'),turning_deg=round(turning(a,b),1)) for a,b,sgn in lobes],
                curvature_norm_at_x={('%.1f'%v):round(float(kap[np.argmin(np.abs(xx-v))]),3) for v in (0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9)})
def edge_blur(name):
    """sigma of the blurred upper silhouette edge (whiteness L*-C across the edge), seed frame, clean silhouette columns."""
    d=np.load(O+f'p{name}_pass2.npz'); c=d['c']; s=d['s']; n=d['n']; U=d['U']; cue=d['cue']
    im,L,C,a,b=load(name); Ls,offs=straighten(L,c,n,40,0.25); Cs,_=straighten(C,c,n,40,0.25); W=Ls-Cs
    w=[]
    for i in np.nonzero((cue==1)&np.isfinite(U))[0][::4]:
        m=(offs>=U[i]-6)&(offs<=U[i]+4); o=offs[m]; p=W[i][m]
        lo_,hi_=np.percentile(p,5),np.percentile(p,95)
        if hi_-lo_<40: continue
        q=(p-lo_)/(hi_-lo_)
        try:
            o10=o[np.argmax(q>0.1)]; o90=o[np.argmax(q>0.9)]
            if 0.2<o90-o10<8: w.append(o90-o10)
        except Exception: pass
    return float(np.median(w)/2.563) if w else None
def face_heights(name):
    s,U,T,F,loC=faces(name); cfg=CFG[name]; sa,sb=cfg['srange']
    h=U-F
    # shadowed lower broad face below the sawn face: first chroma>35 (bench / skin) below the lower edge
    d=np.load(O+f'p{name}_pass2.npz'); c=d['c']; n=d['n']
    im,L,C,a,b=load(name); Cs,offs=straighten(C,c,n,40,0.25); Cs=gaussian_filter(Cs,(2,1)); Ls,_=straighten(L,c,n,40,0.25); Ls=gaussian_filter(Ls,(2,1))
    g=np.full(len(s),np.nan)
    for i in range(len(s)):
        if not np.isfinite(U[i]): continue
        j=int(round((U[i]+T[i]+40)/0.25)); jj=j
        while jj<len(offs)-1 and not (Cs[i,jj]>35 or (Ls[i,jj]>88 and Cs[i,jj]<16 and jj>j+8)): jj+=1
        if jj<len(offs)-1 and Cs[i,jj]>35: g[i]=offs[jj]-(U[i]+T[i])
    tab=[]
    for s0 in np.arange(sa+10,sb,20.0):
        m=(s>=s0-10)&(s<s0+10)
        hh=h[m][np.isfinite(h[m])]; gg=g[m][np.isfinite(g[m])]
        tab.append(dict(arc_from_free_end_px=round(float(sb+ (CFG[name]['tip_s']-sb) - s0),0), top_face_px=(round(float(np.median(hh)),1) if len(hh)>5 else None), below_px=(round(float(np.median(gg)),1) if len(gg)>5 else None)))
    return s,h,g,tab

META={
 '07':dict(strip=3, conf=0.88, near_cut='34', hidden=(0.05,0.02,0.12),
   bench=dict(n_pieces=6, groups='upper group of 2 (pointed crescent = strip 1, and a strip with a sharp pointed left end = strip 2); lower group of 4 stacked strips with a column of label smudges, the lowest one shorter and offset to the right like the root piece 7 (partly hidden behind the held strip); whole loose blade to the right',
              labels_legible=[], note='bench is far out of focus: labels are grey smudges, none readable even after CLAHE/unsharp; identification is by piece count, grouping and outline shape'),
   alternatives=[dict(strip=4,p=0.07,why='if the upper group were strips 1+2 and the lower group 3,5,6,7 (cannot read labels)'),dict(strip=2,p=0.03,why='would need the pointed piece in the upper group to be strip 3, contradicting its sharp left tip')]),
 '08':dict(strip=4, conf=0.88, near_cut='45', hidden=(0.07,0.04,0.13),
   bench=dict(n_pieces=6, groups='upper group of 3 (crescent = strip 1, pointed strip 2, plus one more long strip = strip 3, i.e. the strip held in photo 07 was put back with the upper group); lower group of 3 (two long strips and a shorter one offset to the right = 5, 6, 7); whole loose blade to the right',
              labels_legible=[], note='bench strongly out of focus; labels are smudges; identification by piece count / grouping / outline'),
   alternatives=[dict(strip=5,p=0.07,why='if the lower group were 4,6,7 (labels unreadable)'),dict(strip=3,p=0.03,why='only if the same strip as photo 07 were held again and a piece miscounted')]),
}
REF={
 '07':dict(strip=3,planform='trapezoid: the root-side sawn edge (cut 3|4) overhangs the tip-side one (cut 2|3) by 1.3-2.1 mm at BOTH ends (corner coordinates in scene02/scene05 strips.json); both ends are the moulded blade outline, slightly convex',
           label_position='handwritten 3 at 42-50% of the root-side edge from the left, touching that edge (within ~1 mm) and ~2 mm short of the tip-side edge',
           stray_marker_line='a second, uncut marker line lies on the labelled face ~1 mm inside the TIP-side edge at 24-46% from the left',
           shading_02_05='L* along the strip (labelled face up): flat over the left ~55%, falling steadily by 8-15 units over the right ~40%, sharp drop in the last 3-5% at the right end (p07_p08_shading.png)'),
 '08':dict(strip=4,planform='left end square (both sawn edges end together within 0.2 mm), right end oblique: the tip-side edge (cut 3|4) overhangs the root-side edge (cut 4|5) by 0.8 mm (photo 05) to 2.4 mm (photo 02); right end has a steep, darker ~3 mm end zone',
           label_position='handwritten 4 at 57-64% of the root-side edge from the left (51-60% of the tip-side edge); its stem reaches / crosses the root-side edge, its top stops ~1.5 mm short of the tip-side edge',
           stray_marker_line='a second, uncut marker line lies on the labelled face ~1 mm inside the TIP-side edge at 22-42% from the left; it is NOT seen next to the sawn edge in photo 08, which argues against the tip-side edge + labelled-face-up combination',
           shading_02_05='as strip 3: flat over the left ~55%, falling over the right ~40%, sharp drop at the right end (p07_p08_shading.png)')}
def build(name):
    tr=np.load(O+f'p{name}_trace.npz'); cen=tr['cen']; upper=tr['upper']; lower=tr['lower']; th=tr['th']; zone=tr['zone']; sv=tr['sv']
    im=cv2.imread(P+name+'.png'); H,Wd=im.shape[:2]
    meta=META[name]
    N=normalise(cen); S=shape_stats(N)
    Lc=N['Lc']
    # body-only variant (free-end zone removed)
    kb=int(np.argmax(~zone)) if zone[0] else 0
    Nb=normalise(cen[kb:]); Sb=shape_stats(Nb)
    body=~zone
    th_body=float(np.median(th[body])); 
    # scale
    cuts,mt,vr=cut_lengths()
    cv_=cuts[meta['near_cut']]; chords=[v[1] for k,v in cv_.items() if ('f1.0' in k or 'scene05' in k)]
    Lmm=float(np.mean(chords)); Lsig=float(max(np.std(chords),2.0))
    hid,hlo,hhi=meta['hidden']
    vis_mm=Lmm*(1-hid); pxmm=Lc/vis_mm
    t_mm=th_body/pxmm
    # error budget: hidden fraction, cut length, thickness px (systematic +-1.2 px: burr / corner definition)
    rel=np.sqrt(((hhi-hlo)/2/(1-hid))**2+(Lsig/Lmm)**2+(1.2/th_body)**2)
    alt_cut={'34':'23','45':'34'}[meta['near_cut']]
    Lalt=float(np.mean([v[1] for k,v in cuts[alt_cut].items() if ('f1.0' in k or 'scene05' in k)]))
    blur=edge_blur(name)
    s_seed,h,g,tab=face_heights(name)
    # linear fit of the top-face height vs seed arclength where it is clearly visible
    mk=np.isfinite(h)&(h>3.0)&(s_seed>{'07':290,'08':225}[name])&(s_seed<=CFG[name]['srange'][1])
    pf=np.polyfit(s_seed[mk],h[mk],1) if mk.sum()>20 else None
    tip_s=CFG[name]['tip_s']
    cross_arc=float(tip_s-(1.0-pf[1])/pf[0]) if pf is not None else None      # where h falls to the ~1 px edge-blur floor
    out={}
    out['photo']=f'{name}.png'; out['image_size_wh']=[int(Wd),int(H)]
    out['strip']=dict(most_likely=meta['strip'],confidence=meta['conf'],alternatives_not_excluded=meta['alternatives'],
        evidence=['(a) bench: 6 pieces remain -> one strip is in the hand; '+meta['bench']['groups'],
                  '(b) photo order: 03/04 = strip 1, photo 07 has strips 1+2 set aside in an upper group, photo 08 has three pieces there -> strips are being picked up in number order and put back in the upper group',
                  '(c) held strip is a long, strongly S-shaped full-chord strip (visible chord/thickness = %.1f), not the tip cap or the short root piece; no label is visible on it (see visible_broad_face)'%(Lc/th_body)],
        bench=meta['bench'])
    out['edge_facing_camera']=dict(value='root',confidence=0.72,cut='%s|%s'%tuple(meta['near_cut']),
        note='root-side sawn edge of strip %d = cut %s|%s (the camera looks from the hub side outward along the strip width). NOT readable directly; inferred from the handedness of the S: with this choice the section has the same handedness in the photo-02 frame as the tip-cap section of p03/p04 (whose sawn edge is certainly the root side) and agrees with the shading of the strips in photos 02/05 (L* constant over the left ~55%% and falling steadily over the right ~40%% = surface convex toward the labelled face on the right part). If the tip-side edge faced the camera the S would be mirrored. Alternative (tip side) p~0.28.'%(meta['strip'],meta['near_cut'][0],meta['near_cut'][1]))
    out['pinched_end']=dict(value='left',confidence=0.62,free_end='right',
        note='ends named as in photo 02 with labels upright. LINKED to visible_broad_face: with the root-side edge toward the camera, pinched=left <=> the broad face seen above the sawn edge is the labelled face; pinched=right <=> it is the back. Evidence for left: (1) the free end carries a ~3 mm down-turned, thickened end zone, matching the steep dark end zone seen at the RIGHT ends of the strips in photos 02/05; (2) see visible_broad_face.')
    out['visible_broad_face']=dict(value='labelled',confidence=0.62,image_side='above the sawn face over the free-end ~%d%% of the visible length (smooth, glossy, off-white); over the finger-side part the OTHER broad face is seen from below as a grey shadowed band under the sawn face'%(round(100*(cross_arc/sv[-1])) if cross_arc else 45),
        note=('two thin black ink strokes lie on this face 2-4 mm from the sawn edge at u=961..997, v=614..629, i.e. 43-50%% of the visible length from the free end: consistent with the handwritten 4 seen at grazing incidence (label is at 57-64%% from the left along the root-side edge in photos 02/05) -> labelled face. ' if name=='08' else
              'no ink mark is visible on the face itself in this photo (the label 3 would lie where the face is seen exactly edge-on); value transferred from photo 08, which shows the same grip (same S orientation, same down-turned free end). ')+
             'A thin dark line runs along the corner between this face and the sawn face. The dark, inked burr hangs on the opposite (lower) corner = saw exit side, consistent with sawing from the marked face.')
    out['orientation_joint_probabilities']={'labelled face up + pinched left + root edge near (adopted)':0.55,'back face up + pinched right + root edge near':0.17,'labelled face up + pinched right + tip edge near':0.14,'back face up + pinched left + tip edge near':0.14,
        'note':'the first two differ only by a 180 deg rotation about the viewing axis and give the SAME section in the fan frame; the last two give its mirror image'}
    def r2(a): return [[round(float(u),2),round(float(v),2)] for u,v in a]
    out['trace']=dict(order='free end -> fingers',spacing_px=2.0,
        centerline_px=r2(cen),upper_px=r2(upper),lower_px=r2(lower),
        upper_is='upper corner of the sawn face (toward image top): silhouette edge (whiteness L*-C half level) where nothing lies behind it, thin dark corner line between the sawn face and the visible broad face elsewhere; cubic B-spline, knots every 45 px',
        lower_is='upper corner + sawn-face thickness T(s) along the normal, T linear in arclength, fitted jointly (robust) to the first white->non-white crossing below the face (ink specks skipped); the ragged burr / shadowed lower broad face below it is excluded',
        thickness_px=[round(float(v),2) for v in th],
        zone=['free_end_zone' if z else 'body' for z in zone],
        zone_note='free_end_zone = last ~%d px before the free end: thickened, down-turned, ink-stained end (hand-measured sections, sigma ~2.5 px); may be partly tear-out burr of the saw exit rather than blade shape'%round(float(sv[kb])),
        arc_from_free_end_px=[round(float(v),1) for v in sv],
        centerline_sigma_px=dict(body=0.9,where_background_is_white_or_top_face_just_emerging=1.5,free_end_zone=2.5),
        thickness_body_px=dict(median=round(th_body,2),local_scatter_px=1.9,systematic_px=1.2),
        free_end_px=r2(cen[:1])[0], last_fully_visible_point_px=r2(cen[-1:])[0],
        arc_length_px=round(float(sv[-1]),1),
        hidden_fraction_estimate=hid, hidden_fraction_range=[hlo,hhi],
        hidden_fraction_note='fraction of the full strip length hidden beyond the last fully visible point (finger pinch). Judgement from the grip only: the sawn band is visible under the thumb pad up to the pinch; the photo gives no independent scale. '+('The band tapers into the pinch over a further ~28 px (to u~696) that is not traced.' if name=='08' else 'The band disappears into the shadow between thumb and finger at u~682.'))
    out['perspective']=dict(view_quality=0.75 if name=='07' else 0.8,
        broad_faces_visible=True,
        top_face_visible_height_fit=dict(px_per_px_of_arc=round(float(pf[0]),4) if pf is not None else None, zero_at_arc_from_free_end_px=round(cross_arc,0) if cross_arc else None, zero_at_fraction_of_visible_length=round(cross_arc/float(sv[-1]),2) if cross_arc else None,
              max_px_at_free_end=round(float(np.nanmax(h[mk])),1) if mk.any() else None),
        face_height_table=tab,
        face_height_table_note='top_face_px = height of the broad face seen ABOVE the sawn face (far cut edge higher than near edge; ~1 px floor from edge blur); below_px = extent of non-background material BELOW the sawn face (shadowed lower broad face + burr; ~3-5 px of it is burr even where the face is hidden). None where the background is the blurred white bench strips.',
        apparent_far_edge_rotation_deg=round(float(np.degrees(pf[0])),1) if pf is not None else None,
        obliquity_note='The far sawn edge (10 mm behind) is displaced perpendicular to the near one by an amount that varies linearly along the chord: below it near the fingers (lower face seen in shadow), coincident at the crossover, above it by up to ~%d px at the free end. This is the signature of the blade twist between the two cuts and/or of a line of sight that is oblique to the strip width axis (the two cannot be separated in one photo); the equivalent rotation of the far section about the viewing axis is counter-clockwise on screen. Mean obliquity over the strip is only a few degrees (grazing angle of the top face ~0 at the crossover, ~12-14 deg at the free end, about -5..-10 deg at the fingers).'%(round(float(np.nanmax(h[mk]))) if mk.any() else 0),
        effect_on_camber='Small for the near-edge trace itself: the sawn face is a plane cut and is seen within ~10 deg of face-on, so camber heights are foreshortened by <2%%. The sawn-face thickness is constant along the strip to +-10%% (%.1f px, no trend), so both ends are at nearly the same distance and the chordwise perspective gradient is below ~5%%. The real risk is taking the far edge / broad face for the sawn face: handled by tracing the corner line; residual corner uncertainty 1.5 px where the top face is only 1-5 px high.'%th_body,
        edge_blur_sigma_px=round(blur,2) if blur else None,
        depth_of_field='strip in sharp focus over its whole length (silhouette edge sigma %.1f px); bench and fingers further back are blurred'%(blur if blur else float('nan')),
        strip_centre_px=[round(float(cen[:,0].mean()),0),round(float(cen[:,1].mean()),0)], principal_point_px=[(Wd-1)/2,(H-1)/2])
    def normblock(N,S,th_ref):
        return dict(chord_px=round(N['Lc'],2),camber_norm=[[round(float(a),4),round(float(b),5)] for a,b in zip(N['xs'],N['ys'])],
            max_camber=round(S['max_camber'],4),x_max_camber=round(S['x_max_camber'],3),
            reflex_camber=round(S['min_camber'],4),x_reflex_camber=round(S['x_min_camber'],3),
            end_slope_free_deg=round(S['end_slope_free_deg'],2),end_slope_fingers_deg=round(S['end_slope_fingers_deg'],2),
            end_slope_free_deg_mean_x003_010=round(S['end_slope_free_deg_mean_x003_010'],2),end_slope_fingers_deg_mean_x090_097=round(S['end_slope_fingers_deg_mean_x090_097'],2),
            n_curvature_sign_changes=S['n_curvature_sign_changes'],inflection_x=S['inflection_x'],slope_at_inflections_deg=[round(v,2) for v in S['slope_at_inflections_deg']],
            curvature_lobes=S['curvature_lobes'],curvature_norm_at_x=S['curvature_norm_at_x'],
            plus_y_dir_image_uv=[round(float(v),4) for v in N['ey']],chord_dir_image_uv=[round(float(v),4) for v in N['ex']],
            thickness_over_visible_chord=round(th_ref/N['Lc'],4))
    nb=normblock(N,S,th_body)
    nb['definition']='visible chord: free end (0,0) -> last fully visible point at the fingers (1,0); +y = convex side of the dominant (largest |camber|) lobe'
    nb['plus_y_is_image_side']='up (toward image top)' if N['ey'][1]<0 else 'down (toward image bottom)'
    nb['slope_convention']='angle of the camber-line tangent to the visible chord, atan(dy/dx) in the normalised frame (x from the free end toward the fingers)'
    nb['shape_class']='S-shaped (reflexed)'
    out['normalised']=nb
    nbb=normblock(Nb,Sb,th_body); nbb['definition']='same, but the free-end zone is cut off: chord from the first body point (u=%.1f, v=%.1f; %.0f px of arc from the free end) to the last fully visible point'%(cen[kb,0],cen[kb,1],sv[kb])
    out['normalised_excluding_free_end_zone']=nbb
    amp_pos=S['max_camber']*vis_mm; amp_neg=S['min_camber']*vis_mm
    out['scale']=dict(px_per_mm_estimate=round(pxmm,2),visible_chord_mm=round(vis_mm,1),
        cut_chord_mm=round(Lmm,1),cut_chord_mm_sigma=round(Lsig,1),cut_chord_sources={k:[round(v[0],1),round(v[1],1)] for k,v in cv_.items()},
        cut_chord_note='plan-view length [arc, chord] of cut %s|%s from the rectified strip outlines of scenes 02 and 05 (files loaded at run time); scene 02 is 3-6%% longer than scene 05; mean of scene02(f=1.0) and scene05 chords used'%tuple(meta['near_cut']),
        blade_thickness_mm=round(t_mm,2),blade_thickness_mm_sigma=round(t_mm*rel,2),
        blade_thickness_note='= %.1f px * %.1f mm * (1-%.2f) / %.1f px. Sawn-face width; a cut not square to the blade surface widens it (true thickness possibly 0-6%% less). With the tip-side cut instead (%.1f mm) the value would be %.2f mm.'%(th_body,Lmm,hid,Lc,Lalt,th_body/(Lc/(Lalt*(1-hid)))),
        lobe_toward_plus_y_mm=round(amp_pos,2),lobe_toward_minus_y_mm=round(amp_neg,2),peak_to_valley_mm=round(amp_pos-amp_neg,2),mm_values_rel_uncertainty=round(float(np.sqrt(((hhi-hlo)/2/(1-hid))**2+(Lsig/Lmm)**2)),3))
    out['handedness_invariant']=dict(
        statement='Seen as in photo 02 (labels upright, looking down on the labelled face, tip cap at the top): the part of the cut-%s|%s section nearer the LEFT end bulges AWAY from the viewer (toward the back face), the part nearer the RIGHT end bulges TOWARD the viewer (toward the labelled face), and the last ~3 mm at the right end turn down again toward the back. This holds for both root-edge hypotheses (labelled-up/pinched-left and back-up/pinched-right); only the end-zone attribution (right end) and which lobe is next to the hidden part depend on the choice.'%tuple(meta['near_cut']),
        requires='edge facing the camera = root-side cut (confidence 0.72); mirrored otherwise',
        same_handedness_as='p03/p04 (cut 1|2)')
    out['strip_reference']=REF[name]
    out['normalised']['frame_note']='x runs right-to-left on screen (free end is at the right of the photo) and +y is up on screen, so a plot of camber_norm is the MIRROR image of the photo view; use chord_dir_image_uv / plus_y_dir_image_uv to map back'
    out['normalised']['plus_y_is_strip_side']='labelled (marker) face under the adopted orientation (linked to visible_broad_face); back face if that is flipped'
    out['normalised']['x_runs']="from the strip's RIGHT end (free end, x=0) toward its LEFT end (fingers, x=1) under the adopted orientation, ends named as in photo 02; the hidden part lies beyond x=1"
    out['flags']=[
      'Section is S-shaped (reflexed), not a simple arc: over the free-end ~60%% of the visible chord the camber line is convex toward the visible upper face (max %.1f%% of the visible chord at x=%.2f), then it inflects (x=%.2f) and is concave over the finger-side ~40%%.'%(100*S['max_camber'],S['x_max_camber'],S['inflection_x'][-1] if S['inflection_x'] else float('nan')),
      'Free-end zone (last %d px, about 3 mm): the sawn face thickens (to ~20-23 px) and turns down by %s; it is ink-stained. It matches the steep dark end zone at the right ends of the strips in photos 02/05, but may partly be tear-out burr from the saw exit. Both normalisations (with / without this zone) are given: the chord direction differs by %.1f deg between them.'%(round(float(sv[kb])),'~10 px' if name=='07' else '~4 px',float(np.degrees(np.arccos(np.clip(N['ex']@Nb['ex'],-1,1))))),
      'The grey band under the sawn face on the finger side (photo 07: up to 14 px wide; photo 08: a few px of dark fuzz) is the OTHER broad face seen from below in shadow (chroma 20-27, tinted by skin/bench reflections) plus inked burr, not part of the sawn face. Including it would double the apparent thickness and shift the centre line by up to 7 px.',
      'Far sawn edge appears rotated counter-clockwise on screen relative to the near one by ~%.1f deg (top face visible beyond the crossover at %.0f%% of the visible length from the free end): blade twist between cuts 10 mm apart and/or oblique line of sight. Photos 07 and 08 give the same sense and similar size (5.4 / 4.3 deg).'%(float(np.degrees(pf[0])) if pf is not None else float('nan'),100*cross_arc/float(sv[-1]) if cross_arc else float('nan')),
      'Sawn-face thickness %.1f px = %.2f +- %.2f mm (thickness / visible chord %.4f, identical in photos 07 and 08): thicker than the 1.6 +- 0.25 mm reported for the tip cap in p04.json. Nothing measured on these sections equals 1.1 mm or 11 mm (hub handwriting): thickness ~2.0 mm, S lobe height %.1f mm, visible chord %.0f mm.'%(th_body,t_mm,t_mm*rel,th_body/Lc,amp_pos,vis_mm),
      'Scale is NOT measured in this photo: all mm values rest on the plan-view cut length from scenes 02/05 (which disagree with each other by 3-6 percent) and on the guessed hidden fraction.',
      'Which sawn edge faces the camera cannot be read from this photo alone (no label visible, both edges inked); it is inferred from handedness consistency with p03/p04 and from the shading of the strips in photos 02/05. If it is wrong the section is the mirror image in the fan frame: reverse x (labelled face still up, other end pinched) or, for the other grip, flip y (same end pinched, back face up).']
    out['overlay']=f'p{name}_overlay.png'
    out['overlay_extra']=[f'p{name}_overlay6x_a.png',f'p{name}_overlay6x_b.png',f'p{name}_final_0.png .. _3.png (band straightened along the final centre line, 6x)']
    out['inputs_checked']=dict(scene_files_mtime=mt,verify_report_present=vr,generated_unix=time.time())
    return out,N,Nb
if __name__=='__main__':
    res={}
    for name in ['07','08']:
        res[name]=build(name)
    # cross-comparison (different strips: information only)
    N7,N8=res['07'][1],res['08'][1]
    xs=np.linspace(0,1,201); y7=np.interp(xs,N7['x'],N7['y']); y8=np.interp(xs,N8['x'],N8['y'])
    rms=float(np.sqrt(np.mean((y7-y8)**2))); mx=float(np.max(np.abs(y7-y8)))
    Nb7,Nb8=res['07'][2],res['08'][2]
    yb7=np.interp(xs,Nb7['x'],Nb7['y']); yb8=np.interp(xs,Nb8['x'],Nb8['y']); rmsb=float(np.sqrt(np.mean((yb7-yb8)**2)))
    for name,other in [('07','08'),('08','07')]:
        out=res[name][0]
        out['comparison_with_p'+other]=dict(same_strip=False,note='photos 07 and 08 show DIFFERENT strips (3 and 4; bench piece counts differ: 2+4 vs 3+3), so no same-strip check is possible. For information only: the two normalised camber lines differ by rms %.4f (max %.4f) of the visible chord over the full trace, rms %.4f with the free-end zones removed - neighbouring cuts of the same blade, same grip.'%(rms,mx,rmsb),
            rms_diff_norm=round(rms,4),max_abs_diff_norm=round(mx,4),rms_diff_norm_excluding_free_end_zone=round(rmsb,4))
        save_json(O+f'p{name}.json',out)
        n=out['normalised']; sc=out['scale']
        print(name,'chord %.1f px'%n['chord_px'],'max %.4f @%.3f'%(n['max_camber'],n['x_max_camber']),'reflex %.4f @%.3f'%(n['reflex_camber'],n['x_reflex_camber']),'slopes',n['end_slope_free_deg_mean_x003_010'],n['end_slope_fingers_deg_mean_x090_097'],'nchg',n['n_curvature_sign_changes'],n['inflection_x'],'t/c',n['thickness_over_visible_chord'])
        print('   lobes',n['curvature_lobes'])
        nb=out['normalised_excluding_free_end_zone']; print('   body-only: chord %.1f max %.4f @%.3f reflex %.4f @%.3f nchg %d %s'%(nb['chord_px'],nb['max_camber'],nb['x_max_camber'],nb['reflex_camber'],nb['x_reflex_camber'],nb['n_curvature_sign_changes'],nb['inflection_x']))
        print('   scale',{k:sc[k] for k in ['px_per_mm_estimate','visible_chord_mm','cut_chord_mm','blade_thickness_mm','blade_thickness_mm_sigma','lobe_toward_plus_y_mm','lobe_toward_minus_y_mm','peak_to_valley_mm']})
        print('   persp',{k:out['perspective'][k] for k in ['top_face_visible_height_fit','apparent_far_edge_rotation_deg','edge_blur_sigma_px']})
    print('rms diff',rms,mx,rmsb)

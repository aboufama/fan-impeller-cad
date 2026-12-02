# Assemble p06.json and p09.json from the trace files (p06_trace.npz / p09_trace.npz) + fresh scene metrology.
import json, os, time, numpy as np, cv2
cv2.setNumThreads(1)
from p06_p09_norm import *
from p06_p09_refdims import strip_dims
O='/home/user/fan-cad/work/profiles/'; W='/home/user/fan-cad/work/'
def R(a,n=2):
    a=np.asarray(a,float); return np.round(a,n).tolist()
def atomic(name,obj):
    tmp=O+name+'.tmp'; json.dump(obj,open(tmp,'w'),indent=1); os.replace(tmp,O+name)
def resamp(P,step):
    s=arclen(P); t=np.arange(0,s[-1]+1e-6,step); return np.c_[np.interp(t,s,P[:,0]),np.interp(t,s,P[:,1])],t
def interp_along(P,vals,t):
    s=arclen(P); return np.interp(t,s,vals)
def norm_block(cl,thick_px,extra=None,nseg=5):
    Q,info=normalise(cl); st,sp=shape_stats(Q,nseg=nseg)
    xx=np.linspace(0,1,51); oq=np.argsort(Q[:,0]); cn=np.c_[xx,np.interp(xx,Q[oq,0],Q[oq,1])]; cn[0,1]=0.0; cn[-1,1]=0.0
    d1=sp.derivative(1); d2=sp.derivative(2)
    b=dict(definition="visible chord: free end (0,0) -> last visible point at the fingers (1,0); +y = convex side of the dominant camber",
           chord_px=round(info['chord_px'],1),arc_px=round(float(arclen(cl)[-1]),1),
           camber_norm=R(cn,5),camber_norm_is="the traced centre line itself in the normalised frame, 51 samples at equal x (passes exactly through (0,0) and (1,0)); the statistics below come from a stiff cubic least-squares spline with %d segments fitted to it (rms misfit %.4f)"%(nseg,st['rms_fit_resid']),
           max_camber=round(st['max_camber'],4),x_max_camber=round(st['max_camber_x'],3),
           reflex_camber=round(st['min_y'],4),x_reflex_camber=round(st['min_y_x'],3),
           end_slope_free_deg=round(st['slope_free_end_deg'],1),end_slope_fingers_deg=round(st['slope_finger_end_deg'],1),
           slope_convention="atan(dy/dx) of the spline, mean over x in [0,0.05] (free end) and [0.95,1] (fingers), x from the free end toward the fingers",
           n_curvature_sign_changes=st['n_curvature_sign_changes'],inflection_x=R(st['inflection_x'],3),
           curvature_norm_at_x={str(x):round(float(d2(x)),3) for x in (0.1,0.3,0.5,0.7,0.9)},
           plus_y_dir_image_uv=R(info['ey'],4),chord_dir_image_uv=R(info['ex'],4),
           thickness_over_visible_chord=round(float(thick_px/info['chord_px']),4))
    sens={}
    for ns in (3,4,5,7):
        q,_=shape_stats(Q,nseg=ns); sens[str(ns)]=dict(max_camber=round(q['max_camber'],4),x_max_camber=round(q['max_camber_x'],3),reflex=round(q['min_y'],4),n_sign_changes=q['n_curvature_sign_changes'],inflection_x=R(q['inflection_x'],3))
    b['sensitivity_to_spline_segments']=sens
    if extra: b.update(extra)
    return b,Q
def cmpQ(Q1,Q2):
    xx=np.linspace(0.02,0.98,97)
    yi=lambda Q:(lambda o:np.interp(xx,Q[o,0],Q[o,1]))(np.argsort(Q[:,0]))
    d=yi(Q1)-yi(Q2); return round(float(np.sqrt(np.mean(d**2))),4),round(float(np.abs(d).max()),4)
def inputs_checked():
    o={}
    for sc in ('scene01','scene02','scene05'):
        o[sc]=dict(verify_report_present=os.path.exists(W+sc+'/verify_report.json'),
                   orig_backups=sorted(f for f in os.listdir(W+sc) if f.endswith('.orig')))
    for f in ('scene02/strips.json','scene02/strips_outline_mm.json','scene05/strips.json','scene05/strips_outline_mm.json'):
        o[f+'_mtime']=time.strftime('%H:%M:%S',time.localtime(os.path.getmtime(W+f)))
    o['note']="strip reference dimensions are re-read from these files every time this script runs (never copied)"
    return o
ref2=strip_dims(2); ref4=strip_dims(4); ref7=strip_dims(7)
def best(ref,key):
    v=[ref[s][key] for s in ('scene02','scene05') if key in ref[s]]
    return float(np.mean(v)),float(max(0.5*(max(v)-min(v)),0.02*np.mean(v)))
# =============================== PHOTO 09 ===============================
t=np.load(O+'p09_trace.npz')
cen=t['cenB'][::-1]; corner=t['corner'][::-1]; far=t['farB'][::-1]; thick=t['thick'][::-1]; zone=t['zoneB'][::-1]; sig=t['sigB'][::-1]
P,tt=resamp(cen,2.0); up,_=resamp(corner,2.0)
ia=lambda v: interp_along(cen,v,tt)
upP=np.c_[ia(corner[:,0]),ia(corner[:,1])]; loP=np.c_[ia(far[:,0]),ia(far[:,1])]
ce=t['ce']; m_all=t['m_all']; sil=ce[m_all][::-1]; silP,_=resamp(sil,2.0)
burr=t['burr_px'][m_all&np.isfinite(t['burr'])][::-1]; burrP,_=resamp(burr,3.0)
cenA=t['cenA']; A_near=cenA[t['mA_near']][::-1]; A_full=cenA[m_all][::-1]
T0=float(t['T0']); T0s=float(t['T0_SIG']); TEND=float(t['T_END'])
nb,QB=norm_block(cen,T0,nseg=5)
nb['plus_y_is_image_side']="image right (the side of the crisp burr-free edge and of the smooth face that becomes visible near the free end; burr and ink specks are on the -y side)"
nb['shape_class']="S / reflexed: hump in the free-end half, inflection at x~0.55, finger half nearly straight (|y| < 0.004 chord for x > 0.85). The second sign change at x~0.15 and the small negative y at x < 0.04 come from the hooked last 15 px of the end-zone trace and are not robust (absent in alternative A)."
nb['robust_inflection_x']=[0.55]
nb['max_camber_sigma']=0.008
nb['max_camber_sigma_note']="covers body thickness 10..15 px (0.065..0.070), spline stiffness (0.066..0.068) and the end-zone ambiguity (alternative A: 0.061)"
nbA,QA=norm_block(A_near,T0,nseg=5); nbAf,QAf=norm_block(A_full,T0,nseg=5)
nb_body,_=norm_block(t['cenB'][t['zoneB']==0][::-1],T0,nseg=4)
ch7,ch7s=best(ref7,'tip_side_edge_chord_mm'); rc7,rc7s=best(ref7,'root_side_edge_chord_mm'); mx7,mx7s=best(ref7,'max_extent_mm')
hid=0.05; hid_rng=[0.0,0.15]
ppm=nb['chord_px']/((1-hid)*mx7); ppm_rng=[nb['chord_px']/((1-hid_rng[0])*(mx7+mx7s)),nb['chord_px']/((1-hid_rng[1])*(ch7-ch7s))]
th_mm=T0/ppm; th_sig=th_mm*float(np.hypot(T0s/T0,0.5*(ppm_rng[1]-ppm_rng[0])/ppm))
others={}
for n in ('p10','p11','p08','p07','p04'):
    try:
        d=json.load(open(O+n+'.json')); Qn=np.array(d['normalised']['camber_norm'])
        others[n]=dict(strip=d['strip']['most_likely'],edge=d['edge_facing_camera'].get('cut',d['edge_facing_camera'].get('value')),
                       rms_diff_norm=cmpQ(QB,Qn)[0],max_abs_diff_norm=cmpQ(QB,Qn)[1],rms_diff_alt_A_near=cmpQ(QA,Qn)[0],rms_diff_alt_A_full=cmpQ(QAf,Qn)[0],
                       rms_diff_if_this_trace_reversed=cmpQ(np.c_[1-QB[:,0],QB[:,1]],Qn)[0])
    except Exception as e: others[n]={'error':repr(e)}
bf=t['bf']
j9=dict(
 photo="09.png",image_size_wh=[992,1396],
 strip=dict(most_likely=7,confidence=0.85,
   alternatives_not_excluded=[dict(strip=6,p=0.08,why="if the bench labels were misread and the widest, lowest piece of the bench stack is the root piece 7"),dict(strip=4,p=0.04,why="the fourth bench label is only a blob"),dict(strip=5,p=0.03,why="residual")],
   evidence=["(a) bench (out of focus, blur ~6 px): SIX pieces = small crescent tip cap + five long strips, fanned, seen rotated ~90 deg clockwise relative to photo 02 (tip cap at image right, labels lying on their side). After rotating the crop 90 deg CCW and unsharp masking (p09_bench_rot_ccw.png) the labels read top to bottom '1', '2', '3', blob, '5', '6'; the piece carrying '2' has the pointed left end unique to strip 2, the last piece is the widest (strip 6 is 12-18 % wider than the others) and all five long pieces are ~190-200 px long, none as short as the root piece (147 px vs 181-205 px in photo 02). The piece missing from the bench is therefore 7.",
             "(b) held piece: full visible length 290 px for a body thickness of 12.5 px (ratio 23); strip 7 is the shortest strip (42-44 mm) which gives 6.9 px/mm and a 1.8 mm section, consistent with the 1.6-2.1 mm reported for the other photos; a 55-60 mm strip would need >27 % of its length hidden in the fingers.",
             "(c) no label visible on the held piece (broad face seen only as a 15 px sliver at the free end)."],
   bench=dict(n_pieces=6,labels_legible=["1","2","3","5?","6"],arrangement="tip cap 1 at image right, then 2,3,4,5,6 fanned toward the left (strip long axes roughly vertical in the image); whole loose blade below; held strip in front of the left-most piece (6)"),
   note="Photos are evidently not in strip order: 03/04 = strip 1, 06 = 2, 07 = 3, 08 = 4 (other agents), 09 = 7, 10 = 6, 11 = 5."),
 edge_facing_camera=dict(value="root",cut="root saw cut (hub side of piece 7, not a marker line)",confidence=0.5,
   alternative=dict(value="tip",cut="6|7",p=0.4),
   note="NOT settled. For 'root': every strip photo analysed so far shows the same picture (S with the larger hump in the half near the free end, bulging to image right, crisp edge right, burr left); strip 1 has only a root-side sawn edge, and a tip-side view of a neighbouring section would be the mirror image, so the same picture implies the same (root-side) view; the bright sawn face is free of ink along the whole body, as expected for the un-marked root cut. For 'tip' (cut 6|7): at the free end a smooth grey face 12-15 px wide becomes visible on the image right of the sawn face and a continuous black ink line separates the two (ink specks u~528-529 for v 676-703, black line u~519-521 for v 727-750, black blob at the tip); marker ink exists only on the labelled face along marker cuts, which makes the near cut a marker cut. The normalised shape hardly depends on this choice (see trace.alt_*)."),
 pinched_end=dict(value="left",free_end="right",confidence=0.5,
   note="Ends named as in photo 02 with labels upright. LINKED by handedness to the edge and the face: with the labelled (+Z) face on the image right and the free end down, (root edge near <=> right end free) and (tip edge near <=> left end free). Independent weak cue for 'tip + left end free': the near edge reaches ~16 px (2.3 mm) further than the far corner of the visible face at the free end; on strip 7 the tip-side cut is 2.9 mm longer at the left end. Independent weak cue for 'root + right end free': the free end hooks toward the burr side as the steep right-end zones of strips 4-7 in photos 02/05."),
 visible_broad_face=dict(value="labelled",confidence=0.65,image_side="right of the sawn face, last ~95 px before the free end (thin sliver from v~668, grey tongue 12-15 px wide for v 722-760); no label visible",
   note="taken as the labelled (+Z, marker) face because (i) it is bordered by black marker ink, (ii) it lies on the convex side of the hump (the strips lie label-up as arches in photos 02/05), (iii) saw burr is on the opposite side (saw exit). If it were the back, swap the end assignments above."),
 orientation_joint_probabilities={"labelled face right + root cut near + right end free (left pinched)":0.45,"labelled face right + cut 6|7 near + left end free (right pinched)":0.38,"back face right + root cut near + left end free":0.09,"back face right + cut 6|7 near + right end free":0.08},
 trace=dict(order="free end -> fingers",spacing_px=2.0,n_points=len(P),
   centerline_px=R(P),upper_px=R(upP),lower_px=R(loP),thickness_px=R(ia(thick),2),zone=[int(round(z)) for z in ia(zone.astype(float))],centerline_sigma_px=R(ia(sig),2),
   zone_legend={"0":"body: sawn face seen edge-on, +Z-side corner = crisp silhouette edge","1":"end zone (last ~105 px): smooth broad face visible beside the sawn face; corner = inked line; lower confidence"},
   upper_is="image-right (+y, convex-side) corner of the sawn face. Body: crisp silhouette edge, half-level of the chroma step sampled every 0.5 px in a straightened frame, robust cubic spline (robust sigma %.2f px). End zone: the black marker-ink line left of the smooth face (row-wise sub-pixel L minima, 48 of 90 rows, rms %.2f px about the spline), blended into the silhouette edge between v=602 and v=640"%(float(t['edge_sigma']),float(t['ink_rms'])),
   lower_is="image-left (-y) boundary of the SOLID body = upper + body thickness along the local normal (model, not traced: the left side carries saw burr 5-18 px deep)",
   centerline_is="upper + half the body thickness; cannot be pulled by the burr",
   thickness_body_px=T0,thickness_body_sigma_px=T0s,thickness_end_px=TEND,
   thickness_note="12.5 px = width of the bright, low-texture band next to the crisp edge where it is cleanest (between the finger pads, v 500-540: L stays within 8 units of the band white for 13-14 px; v 545-620: 9-11 px); brackets: 10 px (bright core only) .. 15-16 px (all neutral material at the thinnest burr). End zone: tapered linearly from 12.5 px at v=676 to 4 px at v=727 (white band left of the ink line is 3-4 px wide for v 727-750); the taper between is hidden under a burr blob and is an assumption.",
   silhouette_px=R(silP),silhouette_is="crisp image-right outline of the whole piece (sawn-face corner in the body, far edge of the visible broad face in the end zone), free end -> fingers, 2 px spacing; sigma 0.25 px for v<700, 0.35 px beyond",
   burr_outer_px=R(burrP),burr_outer_is="image-left limit of all neutral (white/grey) material incl. burr, 3 px spacing",
   alt_centerline_A_px=R(resamp(A_full,2.0)[0]),alt_A_is="alternative centre line = crisp silhouette edge + 6.25 px along its whole length (tapering to 4 px at the tip): correct if the grey tongue at the free end is the moulded end face of the blade edge / not the broad face. Differs from the primary line only for v > 664 (by 5-11 px). Under that reading the near sawn face ends at ~(528,722) and the last 50 px belong to the slanted moulded end.",
   free_end_px=R(P[0]),last_visible_point_px=R(P[-1]),end_zone_starts_px=R(cen[np.argmin(np.abs(cen[:,1]-float(t['V_SPLIT'])))]),
   visible_arc_px=round(float(arclen(cen)[-1]),1),
   hidden_fraction_estimate=hid,hidden_fraction_range=hid_rng,
   hidden_fraction_note="the white band is visible between the two finger pads up to v~476 where the pads close on each other; the strip end is at or just beyond that point. Proportions: trace chord 290 px over a 42.6-44.2 mm piece gives 6.6-6.9 px/mm and a 1.8 mm section; hiding 15 % would give 7.8 px/mm. No independent scale in this photo."),
 perspective=dict(view_quality=0.6,
   broad_face_visible=True,broad_face_side="image right, free-end zone only",
   broad_face_width_px_at_v={str(int(v)):round(float(w),1) for v,w in bf[::2]},
   obliquity_deg=dict(body="< 2 (no face visible on the crisp side for v < 664; a face on the burr side would be hidden by the burr up to ~5 deg)",free_end=15.0,free_end_range=[10,20]),
   obliquity_note="near the free end 14-15 px of broad face are visible for a piece 7.5-8.2 mm (52-57 px) wide: the line of sight makes ~15 deg with the local surface there, 0 deg in the body. The change over ~90 px is too fast for blade twist alone (it would need ~15 deg over 8 mm of span): it is the hooked end of the section (surface normal turning) seen with some yaw about the thickness axis, plus perspective (camera 100-250 mm away, piece 43 mm long).",
   effect_on_camber="The traced curve is the NEAR sawn edge, (nearly) a plane curve; a projective view of a plane curve cannot create or remove an inflection. Rotation about the chord axis scales camber heights by cos (3 % at 15 deg); yaw about the thickness axis foreshortens the chord and inflates camber/chord by 1/cos (6 % at 20 deg). In the end zone the centre line relies on the inked corner (primary) or on the silhouette (alternative A); they differ by 5-11 px = 0.02-0.04 chord, which moves the free-end slope by ~15 deg but max camber only from 0.067 to 0.061.",
   camber_amplitude_relative_uncertainty=0.12,normalised_x_uncertainty=0.03,
   edge_blur_sigma_px=1.2,depth_of_field="held piece sharp along its whole length (crisp edge 10-90 % width 2.2-3.8 px, median 3.1 px); bench pieces defocused (blur ~6 px), labels only readable after unsharp masking"),
 normalised=nb,
 normalised_body_only=dict(note="same, restricted to zone 0 (fingers to v=664, 65 % of the arc): independent of the end-zone interpretation",**{k:nb_body[k] for k in ('chord_px','camber_norm','max_camber','x_max_camber','reflex_camber','x_reflex_camber','n_curvature_sign_changes','inflection_x')}),
 normalised_alt_A=dict(near_face_only=dict(note="alternative A, chord ending where the sawn face would end (crisp-edge station 251, ~v=722)",**{k:nbA[k] for k in ('chord_px','camber_norm','max_camber','x_max_camber','reflex_camber','x_reflex_camber','n_curvature_sign_changes','inflection_x')}),
                       full_silhouette=dict(note="alternative A along the whole silhouette to the tip",**{k:nbAf[k] for k in ('chord_px','camber_norm','max_camber','x_max_camber','reflex_camber','x_reflex_camber','n_curvature_sign_changes','inflection_x')}),
                       rms_diff_primary_vs_full_silhouette=cmpQ(QB,QAf)[0]),
 scale=dict(px_per_mm_estimate=round(ppm,2),px_per_mm_range=R(ppm_rng,2),
   blade_thickness_mm=round(th_mm,2),blade_thickness_mm_sigma=round(th_sig,2),blade_thickness_mm_range=R([(T0-T0s)/ppm_rng[1],(T0+T0s)/ppm_rng[0]],2),
   edge_thickness_free_end_mm=round(TEND/ppm,2),edge_thickness_note="4 px white band left of the ink line at the free end; only meaningful under the primary (inked-corner) reading; +-0.3 mm",
   visible_chord_mm=round(nb['chord_px']/ppm,1),max_camber_mm=round(nb['max_camber']*nb['chord_px']/ppm,2),reflex_camber_mm=round(nb['reflex_camber']*nb['chord_px']/ppm,2),
   note="scale = trace chord %.0f px / ((1 - hidden %.2f) x longest extent of piece 7, %.1f mm). If the near edge is the root cut the body section may include root-fillet material; a saw cut not square to the surface also inflates the apparent thickness."%(nb['chord_px'],hid,mx7),
   handwriting_11mm_note="the body thickness here is 1.8 +- 0.4 mm, not 1.1 mm (1.1 mm would need 11.4 px/mm, i.e. only 25 mm of the piece in view); the thin edge at the free end is ~0.6 mm. Nothing in this photo measures 11 mm (max camber ~2.8 mm, piece width 7.5-10.5 mm)."),
 strip_reference=dict(strip7=ref7,cut_6_7_chord_mm=round(ch7,2),root_cut_chord_mm=round(rc7,2),max_extent_mm=round(mx7,2),
   end_obliquity_photo02_mm=dict(left_end_tip_side_longer=2.9,right_end_tip_side_longer=2.4),note="read fresh from scene02/scene05 strips_outline_mm.json; plan-view chords of pieces lying arched on the bench"),
 overlay="p09_overlay.png",overlay_extra=["p09_overlay_end.png (12x, free-end zone)","p09_texture.png (photo / local texture / L maps)","p09_bench_rot_ccw.png (bench labels)"],
 overlay_legend="6x crop, left raw, right annotated: red = centre line (primary), green = crisp silhouette edge, yellow = inked corner of the sawn face in the end zone (cyan dots = measured ink minima), blue = -Z-side boundary of the solid body (model), magenta = burr envelope, orange = alternative centre line A; red rulers in full-resolution px",
 handedness_invariant=dict(statement="Whatever the identification of ends and faces: with the piece hanging from the fingers the camber line is an S whose larger hump lies in the half near the FREE end and bulges toward the image right, the side of the crisp burr-free edge and of the smooth face that becomes visible at the free end; burr and ink specks are on the image left. A weak reflex lobe (toward image left) lies in the half near the fingers only in the alternative/near-face readings; in the primary trace the finger half is nearly straight.",
   hump_free_end_mm=round(nb['max_camber']*nb['chord_px']/ppm,2),visible_chord_mm=round(nb['chord_px']/ppm,1),mm_values_scale_uncertainty_rel=0.1),
 comparison_with_other_photos=dict(note="normalised camber, rms over x in [0.02,0.98]; other agents' files as found when this script ran. Photo 10 was read by its agent as cut 6|7 seen from strip 6, i.e. possibly the SAME cut as here.",**others),
 inputs_checked=inputs_checked(),
 scripts=["p06_p09_lib.py","p06_p09_view.py","p09_bench_rot.py","p09_s1.py","p09_s2.py","p09_s3.py","p09_s4.py","p09_show.py","p09_final.py","p06_p09_norm.py","p06_p09_refdims.py","p06_p09_report.py"],
 flags=["edge facing the camera (root cut vs cut 6|7) and hence which end is free are NOT settled (0.5 / 0.4); the linked handedness rule is given so the choice can be made globally",
        "end zone (last ~35 % of the arc from the free end): two readings of the grey smooth face (broad face vs moulded end face) move the centre line by 5-11 px; primary = inked corner, alternative A = silhouette; sigma there set to 3 px, systematic up to 11 px",
        "body thickness is a bracketed estimate (10-15 px): the -Z-side boundary is buried in saw burr",
        "if the near edge is the root cut it is not a marker cut: the hub-side cut is concave/ragged in plan view (photos 02/05), i.e. not a plane section at a 10 mm station"])
# =============================== PHOTO 06 ===============================
t6=np.load(O+'p06_trace.npz'); f6=np.load(O+'p06_s4_fit.npz')
cen6=t6['cen'][::-1]; left6=t6['left'][::-1]; right6=t6['right'][::-1]; zone6=t6['zone'][::-1]; hw6=t6['hw'][::-1]
P6,tt6=resamp(cen6,3.0); ia6=lambda v: interp_along(cen6,v,tt6)
z6=np.round(ia6(zone6.astype(float))).astype(int)
sig6=np.where(z6==0,3.0,np.where(z6==1,6.0,4.0))
L6=np.c_[ia6(left6[:,0]),ia6(left6[:,1])]; R6=np.c_[ia6(right6[:,0]),ia6(right6[:,1])]
fw=2*ia6(hw6)
nb6,Q6=norm_block(cen6,12.0,nseg=4)
nb6['plus_y_is_image_side']="image right"
nb6['shape_class']="S / reflexed (1 inflection at x~0.47): hump 0.058 in the free-end half, reflex lobe -0.016 in the finger half; the hump lies entirely in the weakly measured zones 1-2"
nb6['max_camber_sigma']=0.015
nb6['thickness_over_visible_chord']=None
nb6['thickness_over_visible_chord_note']="not measurable (defocus); an assumed 12 px body would give 0.026"
nb6m,_=norm_block(t6['cen'][t6['zone']==0][::-1],12.0,nseg=3)
c23,c23s=best(ref2,'root_side_edge_chord_mm'); mx2,mx2s=best(ref2,'max_extent_mm'); mx4,_=best(ref4,'max_extent_mm')
hid6=0.10; hid6_rng=[0.03,0.20]
ppm6=nb6['chord_px']/((1-hid6)*mx2); ppm6_rng=[nb6['chord_px']/((1-hid6_rng[0])*(mx2+mx2s)),nb6['chord_px']/((1-hid6_rng[1])*(mx2-mx2s))]
wA=f6['wA']; fwhm_med=float(np.median(wA)); fwhm_p10=float(np.percentile(wA,10))
others6={}
for n in ('p04','p07','p08','p10','p11'):
    try:
        d=json.load(open(O+n+'.json')); Qn=np.array(d['normalised']['camber_norm'])
        others6[n]=dict(strip=d['strip']['most_likely'],rms_diff_norm=cmpQ(Q6,Qn)[0],max_abs_diff_norm=cmpQ(Q6,Qn)[1],rms_diff_if_this_trace_reversed=cmpQ(np.c_[1-Q6[:,0],Q6[:,1]],Qn)[0])
    except Exception as e: others6[n]={'error':repr(e)}
j6=dict(
 photo="06.png",image_size_wh=[926,1342],
 strip=dict(most_likely=2,confidence=0.8,
   alternatives_not_excluded=[dict(strip=4,p=0.17,why="the bench piece between '5' and '3' is almost entirely hidden behind the defocused held strip (only its top end at u 437-462, v~620 is seen); its label cannot be read, so the two missing labels 2 and 4 cannot be told apart directly. A blurred dark smudge at (476,735), where that piece's label should be, is consistent with either digit."),dict(strip=3,p=0.03,why="residual")],
   evidence=["(a) bench IN FOCUS: labels '7','6','5','3' read directly on four strips lying side by side (rotated ~110 deg clockwise vs photo 02: tips point to image right) and '1' on the tip cap lying apart to the right; a sixth piece lies between '5' and '3' (top end visible, bottom hidden behind the held strip): order on the bench 7,6,5,X,3 with X in the slot of 4, hence X=4 and the held piece is 2. The tip cap set aside to the right fits strips 1 and 2 having been taken from the stack in turn.",
             "(b) held piece: visible arc 477 px, blur-limited width; its length cannot be compared with its width. Strips 2 and 4 differ by only 8 % in length.",
             "(c) no label visible on the held piece.",
             "(d) photo order: 03/04 show strip 1, 07 strip 3 and 08 strip 4 according to the other agents, so 06 = strip 2 fits the sequence 1,2,3,4."],
   bench=dict(n_pieces=6,labels_legible=["7","6","5","3","1"],arrangement="left to right: 7, 6, 5, (hidden piece), 3 side by side with their long axes ~20 deg from the image vertical; tip cap 1 apart at the right; loose whole blade at the bottom; held strip crosses in front of the hidden piece")),
 edge_facing_camera=dict(value="root",cut="2|3",confidence=0.4,
   note="cannot be read from this photo (edge faces defocused, ends not resolved). Weak inference from consistency with the sharp photos: the S has the same handedness here (larger hump in the half near the free end, bulging to image right, a broad face appearing on the image right toward the free end), which implies the same grip and viewing side as the others; strip 1 can only show its root-side cut. Treat as a prior, not a measurement."),
 pinched_end=dict(value=None,free_end=None,confidence=0.0,note="indeterminable here. LINK: if the broad face on the image right is the labelled (+Z) face, (root edge near <=> right end free) and (tip edge near <=> left end free); 'right end free' would follow from the prior above (p~0.4)."),
 visible_broad_face=dict(value="labelled",confidence=0.45,image_side="right of the (darker, inked) sawn edge over the lower ~30 % of the visible length: the object is 40 px wide at v=830 (dark grey left third, white right two thirds) against 21-27 px higher up",
   note="taken as the labelled face only because it lies on the convex side of the hump; no ink or label can be made out"),
 trace=dict(order="free end -> fingers",spacing_px=3.0,n_points=len(P6),
   centerline_px=R(P6),upper_px=[R(p) if z==0 else None for p,z in zip(R6,z6)],lower_px=R(L6),
   thickness_px=[round(float(w),1) if z==0 else None for w,z in zip(fw,z6)],zone=[int(z) for z in z6],centerline_sigma_px=R(sig6,1),
   zone_legend={"0":"strip against skin / bench (fingers to v~618): midpoint of the chroma dip, measured","1":"strip crossing the in-focus WHITE bench strips (v 620-808): ridge of the blurred dark-grey sawn face after removing the sharp gap lines by a 9 px grey closing; weak, +-6 px","2":"free-end zone (v 822-874; rows v > 866 extrapolated straight): left chroma half-level edge + 6 px (half of an ASSUMED 12 px body); +-4 px"},
   upper_is="image-right half-level boundary of the defocused band (zone 0 only; elsewhere the broad face / white bench strips hide it: null)",
   lower_is="image-left boundary: zone 0 = half-level of the chroma dip (blurred); zone 2 = measured left chroma edge of the piece (true edge within ~1.5 px); zone 1 = centre line + 6 px (assumed)",
   centerline_is="zone 0: midpoint of the blurred band (rms 0.5 px about a cubic spline, but the band includes any visible broad face: systematic up to 3 px); zones 1-2: centre of the inked sawn face as described; one cubic least-squares spline through all points (weights 1 / 0.25 / 0.35)",
   thickness_is="FWHM of the blurred band (blur-limited, NOT the blade thickness)",
   band_fwhm_px=dict(median=round(fwhm_med,1),p10=round(fwhm_p10,1),p90=round(float(np.percentile(wA,90)),1)),
   free_end_px=R(P6[0]),last_visible_point_px=R(P6[-1]),visible_arc_px=round(float(arclen(cen6)[-1]),1),
   free_end_note="the dark-grey sawn face runs into the edge of the loose whole blade at v~874 and is not seen over the white blade beyond (it would show as a 20-unit dip in L): free end at v = 874 +- 5",
   hidden_fraction_estimate=hid6,hidden_fraction_range=hid6_rng,
   hidden_fraction_note="the band is visible up to v~420 where the finger pads close; a fingertip pinch plausibly holds 3-10 mm more. No scale and no resolved end: judgement only."),
 perspective=dict(view_quality=0.2,broad_face_visible=True,broad_face_side="image right, lower ~30 % (toward the free end)",
   broad_face_width_px_at_v={"812":20,"830":26,"850":20},
   obliquity_deg=dict(upper_part="unknown, small (band width is blur-limited)",free_end=17.0,free_end_range=[10,25]),
   obliquity_note="near the free end the piece is ~40 px wide where the sawn face alone would be ~12-14 px: ~26 px of broad face over a 10 mm (~90 px) wide strip = ~17 deg between the line of sight and the surface; no broad face is resolved in the upper 55 %. Same pattern as in the sharp photos (07, 08, 10, 11, 09): edge-on near the fingers, broad face opening on the image right toward the free end.",
   effect_on_camber="as for photo 09; in addition the upper part of the trace is the centre of the whole blurred object, the lower part the centre of the sawn face only, which can bend the line by up to ~3 px between the two (0.006 chord).",
   camber_amplitude_relative_uncertainty=0.3,normalised_x_uncertainty=0.05,
   edge_blur_sigma_px=7.0,depth_of_field="focus is on the bench: the held strip is defocused by a blur disc of ~15-20 px diameter (band FWHM 21-27 px, finger outline 10-90 % width ~12 px); the blur is about the same from the fingers to the free end, so the strip is roughly parallel to the image plane"),
 normalised=nb6,
 normalised_measured_zone_only=dict(note="zone 0 only (finger-side 43 % of the arc), chord over that part: the only part measured without assumptions",**{k:nb6m[k] for k in ('chord_px','camber_norm','max_camber','x_max_camber','n_curvature_sign_changes','inflection_x')}),
 scale=dict(px_per_mm_estimate=round(ppm6,2),px_per_mm_range=R(ppm6_rng,2),
   blade_thickness_mm=None,blade_thickness_mm_upper_bound=round(fwhm_p10/ppm6_rng[0],2),
   blade_thickness_mm_deconvolved=dict(value=round(13.0/ppm6,2),sigma=0.7,note="band FWHM 21.5 px (cleanest stretch) with a line-spread FWHM of 15-18 px gives an object width of 11-15 px; low confidence, do not use for the model"),
   visible_chord_mm=round(nb6['chord_px']/ppm6,1),max_camber_mm=round(nb6['max_camber']*nb6['chord_px']/ppm6,2),reflex_camber_mm=round(nb6['reflex_camber']*nb6['chord_px']/ppm6,2),
   note="scale = trace chord %.0f px / ((1 - hidden %.2f) x longest extent of strip 2, %.1f mm); for strip 4 (%.1f mm) the scale would be %.2f px/mm"%(nb6['chord_px'],hid6,mx2,mx4,nb6['chord_px']/((1-hid6)*mx4)),
   handwriting_11mm_note="nothing measurable here relates to 11 mm or 1.1 mm (thickness not resolved)"),
 strip_reference=dict(strip2=ref2,strip4=ref4,cut_2_3_chord_mm=round(c23,2),max_extent_strip2_mm=round(mx2,2),note="read fresh from scene02/scene05 strips_outline_mm.json; strip 2 is a crescent: its tip-side cut (1|2) is only ~35 mm long against ~57 mm for the root-side cut (2|3)"),
 overlay="p06_overlay.png",overlay_extra=["p06_st2_0.png / p06_st2_1.png (straightened frame with the measured points)","p06_v_end.png (free end, 8x)","p06_bench.png, p06_v_tops.png (bench labels and the hidden piece)"],
 overlay_legend="4x crop, left raw, right annotated: red = centre line zone 0 (measured), orange/yellow = zones 1/2 (weak), green/blue = half-level boundaries of the blurred band (zone 0), dark green = left boundary (zones 1-2), cyan dots = raw chroma-dip midpoints; red rulers in full-resolution px",
 handedness_invariant=dict(statement="With the piece hanging from the fingers the camber line is an S: larger hump in the half near the FREE end bulging to the image right, shallow reflex lobe in the half near the fingers; a broad face opens on the image right toward the free end. Same sense as in the sharp photos.",
   hump_free_end_mm=round(nb6['max_camber']*nb6['chord_px']/ppm6,2),lobe_finger_end_mm=round(-nb6['reflex_camber']*nb6['chord_px']/ppm6,2),visible_chord_mm=round(nb6['chord_px']/ppm6,1),mm_values_scale_uncertainty_rel=0.15),
 comparison_with_other_photos=dict(note="normalised camber, rms over x in [0.02,0.98]",**others6),
 inputs_checked=inputs_checked(),
 scripts=["p06_p09_lib.py","p06_p09_view.py","p06_s1.py","p06_s2.py","p06_s4.py (supersedes p06_s3.py)","p09_show.py","p06_final.py","p06_p09_norm.py","p06_p09_refdims.py","p06_p09_report.py"],
 flags=["held strip strongly defocused (focus on the bench): centre line good to ~3 px only in the finger-side 43 % of the arc; the rest is bridged with weak cues (white strip on white strips) and an assumed body width",
        "blade thickness NOT measurable in this photo",
        "strip 2 vs 4 rests on the bench order only; edge / end assignments are priors",
        "the previous agent's scratch files p06_p09_allphotos_*.png, p06_p09_bench*.png, p09_bench_deconv.*, p09_maps.*, p09_trace1.py, p09_trace2.py, p09_rows.npy, p09_edge_init.npy, p09_straight1_*.png are not used by the final result"])
# ---------------- cross comparison ----------------
rms,mx=cmpQ(Q6,QB)
comp=dict(same_strip=False,same_strip_note="photo 06 = strip 2 (near the tip), photo 09 = piece 7 (root): different strips, so agreement is not expected",
          rms_diff_norm=rms,max_abs_diff_norm=mx,rms_diff_norm_if_one_trace_reversed=cmpQ(np.c_[1-Q6[:,0],Q6[:,1]],QB)[0],
          max_camber=[nb6['max_camber'],nb['max_camber']],x_max_camber=[nb6['x_max_camber'],nb['x_max_camber']],reflex_camber=[nb6['reflex_camber'],nb['reflex_camber']],order=["photo06","photo09"],
          note="both are S-shaped with the hump in the free-end half bulging to the same image side; the hump of strip 2 sits nearer the free end (x 0.26 vs 0.37) and its finger-side reflex is deeper, but photo 06 is too blurred for the difference to be significant")
j6['comparison_with_p09']=comp; j9['comparison_with_p06']=comp
atomic('p06.json',j6); atomic('p09.json',j9)
print('p09: chord %.1f px, max camber %.4f @ %.3f, reflex %.4f @ %.3f, slopes %.1f / %.1f, nchg %d %s, ppm %.2f %s, t %.2f +- %.2f mm'%(nb['chord_px'],nb['max_camber'],nb['x_max_camber'],nb['reflex_camber'],nb['x_reflex_camber'],nb['end_slope_free_deg'],nb['end_slope_fingers_deg'],nb['n_curvature_sign_changes'],nb['inflection_x'],ppm,R(ppm_rng,2),th_mm,th_sig))
print('p06: chord %.1f px, max camber %.4f @ %.3f, reflex %.4f @ %.3f, slopes %.1f / %.1f, nchg %d %s, ppm %.2f %s'%(nb6['chord_px'],nb6['max_camber'],nb6['x_max_camber'],nb6['reflex_camber'],nb6['x_reflex_camber'],nb6['end_slope_free_deg'],nb6['end_slope_fingers_deg'],nb6['n_curvature_sign_changes'],nb6['inflection_x'],ppm6,R(ppm6_rng,2)))
print('09 vs others',json.dumps(others)); print('06 vs others',json.dumps(others6)); print('06 vs 09',json.dumps(comp)[:300])
print('sizes',os.path.getsize(O+'p06.json'),os.path.getsize(O+'p09.json'))

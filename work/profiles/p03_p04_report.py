"""Final report for photos 03 and 04: JSON files + overlay PNGs.  Run after p04_final.py, p03_p04_match.py, p03_final.py."""
import cv2, json, numpy as np
from p03_p04_lib import *
from p03_p04_overlay import overlay

def rl(a,nd=2): return np.round(np.asarray(a,float),nd).tolist()

def shape_stats(center_free_first):
    r=normalise(center_free_first)
    x=r['x']; y=r['y']
    # extrema straight from the traced curve; slopes/curvature from a degree-6 polynomial of the normalised curve
    imax=np.argmax(y); imin=np.argmin(y)
    p=np.polyfit(x,y,6); xx=np.linspace(0,1,1001)
    d1=np.polyval(np.polyder(p),xx); d2=np.polyval(np.polyder(p,2),xx)
    kap=d2/(1+d1**2)**1.5; ang=np.degrees(np.arctan(d1))
    # inflections: curvature sign changes in 0.04..0.96, keeping only those between arcs that each turn the tangent by >= 2 deg
    core=np.nonzero((xx>0.04)&(xx<0.96))[0]
    sg=np.sign(kap[core]); brk=np.nonzero(np.diff(sg)!=0)[0]
    bounds=np.r_[core[0],core[brk]+1,core[-1]]
    segs=[(bounds[i],bounds[i+1],ang[bounds[i+1]]-ang[bounds[i]]) for i in range(len(bounds)-1)]
    sig=[sg_ for sg_ in segs if abs(sg_[2])>=2.0]
    infl=[]
    for a_,b_ in zip(sig[:-1],sig[1:]):
        if np.sign(a_[2])!=np.sign(b_[2]): infl.append(float(0.5*(xx[a_[1]]+xx[b_[0]])))
    out=dict(
        chord_px=r['chord_px'], arc_px=r['arc_len_px'],
        camber_norm=[[round(float(a),4),round(float(b),5)] for a,b in zip(r['xs'],r['ys'])],
        max_camber=round(float(y[imax]),4), x_max_camber=round(float(x[imax]),3),
        reflex_camber=round(float(y[imin]),4), x_reflex_camber=round(float(x[imin]),3),
        end_slope_free_deg=round(float(ang[20]),2), end_slope_fingers_deg=round(float(ang[980]),2),
        end_slope_free_deg_mean_x003_010=round(float(np.degrees(np.arctan(d1[(xx>=0.03)&(xx<=0.10)].mean()))),2),
        end_slope_fingers_deg_mean_x090_097=round(float(np.degrees(np.arctan(d1[(xx>=0.90)&(xx<=0.97)].mean()))),2),
        mid_slope_deg=round(float(np.degrees(np.arctan(d1[(xx>=0.45)&(xx<=0.55)].mean()))),2),
        slope_convention='angle of the camber-line tangent to the visible chord, dy/dx in the normalised frame (x from the free end toward the fingers)',
        n_curvature_sign_changes=int(len(infl)), inflection_x=[round(float(v),3) for v in infl],
        turning_angles_deg=[round(float(sg_[2]),1) for sg_ in sig],
        curvature_norm_at_x={str(v):round(float(np.interp(v,xx,kap)),3) for v in (0.1,0.3,0.5,0.7,0.9)},
        shape_class='S-shaped (reflexed): single inflection near mid-chord' if len(infl)==1 else ('C-shaped' if len(infl)==0 else 'multiple inflections'),
        plus_y_dir_image_uv=rl(r['ey'],4), chord_dir_image_uv=rl(r['ex'],4))
    return out,r

# ---------------- reference measurements of strip 1 in the plan-view photos (read off gridded 6x crops p03_ref0?_strip1_grid.png)
ref=dict(
  photo02=dict(cut_left_tip_px=[179,780],cut_right_end_px=[298,805],cut_chord_px=121.6,strip_pitch_px=[35.4,36.4],tipcap_max_width_px=16.0),
  photo05=dict(cut_left_tip_px=[298,956],cut_right_end_px=[432,975.5],cut_chord_px=136.4,strip_pitch_px=[37.9,40.2],tipcap_max_width_px=21.5),
  strip1_sawn_edge_chord_mm=34.5, strip1_sawn_edge_chord_mm_sigma=2.0,
  strip1_max_width_mm=5.0, strip1_max_width_mm_sigma=0.8,
  note=("Strip 1 is the tip cap: one sawn edge only (cut 1|2, toward the root), the other edge is the moulded tip arc. Plan-view chord of its sawn edge = "
        "121.6 px (photo 02) / 136.4 px (photo 05); strip pitch 35.4-36.4 px (02) / 37.9-40.2 px (05) taken as 10 mm -> 33.8 / 35.0 mm. "
        "Left end (labels upright) is a sharp point (tip arc meets the cut at ~20-25 deg), right end is blunt (~45 deg); widest (about 5 mm, NOT 10 mm) at ~63% from the left end; label '1' at ~55%."))

L1=ref['strip1_sawn_edge_chord_mm']; hid=0.10; hid_rng=[0.03,0.20]

# ================= photo 04 =================
t=np.load(O+'p04_trace.npz'); ss=t['ss']
cen=t['center']; up=t['upper']; lo=t['lower']; lom=t['lower_meas']; sil=t['sil_low']; Tb=float(t['T_body'])
st4,r4=shape_stats(cen[::-1])
st4_alt,_=shape_stats((0.5*(up+lom))[::-1])
idx=np.unique(np.r_[np.arange(0,len(ss),4),len(ss)-1])[::-1]      # free end first, 2 px spacing
px_per_mm4=st4['arc_px']/(L1*(1-hid))
t_mm=Tb/px_per_mm4
edge_sig=np.load(O+'p04_edge_sigma.npy')
d2=np.load(O+'p04_straight2.npz')
k16=np.argmin(np.abs(d2['s']-16.0)); vanish=d2['c'][k16]
gray_w=3.9; strip_w_mm=4.5
obliq=float(np.degrees(np.arctan((gray_w/px_per_mm4)/strip_w_mm)))
J4=dict(
  photo='04.png', image_size_wh=[1124,1532],
  strip=dict(most_likely=1, confidence=0.9,
     alternatives_not_excluded=[dict(strip=2,p=0.05,why='only if a piece on the blurred bench were miscounted')],
     evidence=["(a) bench: 6 pieces remain, in the same fanned arrangement as photo 03 (where the labels 2,3,4,5,6,7 are all legible); labels in 04 are blurred smudges only",
               "(b) the speckle (marker ink) pattern on the sawn face matches photo 03 with local correlation 0.99 -> same strip, same edge, same grip as 03",
               "(c) no label visible on the held strip (seen edge-on)",
               "(d) consistent with photos taken in strip order"],
     bench=dict(n_pieces=6, labels_legible=[], arrangement='pieces regrouped into a fan rotated ~120 deg cw vs photo 02; pointed strip 2 at upper right; whole loose blade to the lower right')),
  edge_facing_camera=dict(value='root', confidence=0.9,
     note='strip 1 (tip cap) has only one sawn edge, the cut 1|2 on its root side; the face seen is ink-speckled and saw-streaked, i.e. sawn, not the moulded tip arc. Confidence is conditional on the strip identification.'),
  pinched_end=dict(value='right', confidence=0.6, free_end='left',
     note=("Ends named as in photo 02 with labels upright. Weak evidence: the visible sliver of broad face (grey band on the lower-left of the sawn face) is 3-5 px wide from the fingers "
           "to ~60% of the visible length and vanishes over the last 30% toward the free end; with roughly constant obliquity its width follows the tip-cap planform, which rises steeply from the blunt right end and "
           "tapers gradually to the sharp left end -> free end = sharp left end. Burr along the lower edge near the free end could hide a narrow band, so this is not conclusive.")),
  visible_broad_face=dict(value='labelled', confidence=0.55, image_side='lower-left of the sawn face (in shadow, grey-olive)',
     note=("Geometrically LINKED to pinched_end: sawn edge = root side, so pinched=right <=> the lower-left face is the labelled/marker face; pinched=left <=> it is the back. "
           "No marker ink is visible on the grey band itself (slightly against 'labelled'). Flip both together if other evidence disagrees.")),
  trace=dict(
     order='free end -> fingers', spacing_px=2.0,
     centerline_px=rl(cen[idx]), upper_px=rl(up[idx]), lower_px=rl(lo[idx]),
     upper_is='upper-right boundary of the sawn face: clean, crisp edge (sub-pixel half-level of L, robust cubic LSQ spline with ~70 px knot spacing). Its last ~9 px before the free end are extrapolated: the real corner there is rounded (moulded blade edge), see overlay',
     lower_is='lower-left boundary of the solid sawn face = upper boundary + constant body thickness (15.3 px) along the local normal',
     lower_white_edge_px=rl(lom[idx]), lower_white_edge_is='measured lower edge of the white band INCLUDING saw burr (robust spline); coincides with lower_px for the first ~60% from the fingers, lies 2-3 px outside it near the free end',
     silhouette_lower_px=rl(sil[idx]), silhouette_lower_is='outer low-chroma silhouette on the lower-left: includes the visible sliver of broad face (grey band)',
     thickness_px=rl(t['thick_meas'][idx]), thickness_px_is='white-band width along the curve incl. burr (same sampling as centerline_px)',
     thickness_body_px=round(Tb,2), thickness_body_px_iqr=[14.65,16.35], thickness_white_band_free_third_px=18.1,
     centerline_sigma_px=dict(first_65pct_from_fingers=0.4, last_30pct_to_free_end=0.8,
        note='near the free end the white band is 18 px wide; if that is solid face rather than burr the centre line there lies up to 1.4 px further to the lower-left (see normalised.sensitivity)'),
     upper_edge_fit_residual_px=dict(mad_sigma=round(float(t['sig_top']),2), edge_blur_sigma_px=round(float(edge_sig[:,1].mean()),2)),
     free_end_px=rl(cen[-1]), last_fully_visible_point_px=rl(cen[0]),
     band_vanishes_between_fingers_px=rl(vanish), partially_visible_extra_length_px=16.5,
     hidden_fraction_estimate=hid, hidden_fraction_range=hid_rng,
     hidden_fraction_note=("fraction of the 34.5 mm sawn edge NOT covered by the trace. No independent scale in this photo, so it is weakly constrained: the trace (301.5 px) cannot exceed the strip (-> >=8.3 px/mm) "
                           "and the thumb nail (~115 px wide, >=11 mm) gives <=10.5 px/mm -> hidden 0-17%; a fingertip pinch plausibly hides 2-5 mm. Low confidence.")),
  perspective=dict(
     view_quality=0.75,
     broad_face_visible=True, broad_face_band_width_px=dict(s_fingers_to_60pct=3.9, s_60_to_70pct=1.3, last_30pct=0.0),
     obliquity_deg=round(obliq,1), obliquity_deg_range=[3.0,8.0],
     obliquity_note=("tilt of the view direction out of the cut plane's normal, about the chord axis, toward the lower-left broad face: grey band 3.9 px ~ 0.40 mm over a ~4.5 mm deep tip cap. "
                     "It foreshortens camber heights by cos(5 deg) = 0.4% only: negligible."),
     tilt_about_thickness_axis=("not directly observable. It foreshortens the chord (inflating camber/chord by 1/cos) and, at close range, makes the image scale vary along the strip. "
                                "Focus bounds it only loosely: the upper-edge blur sigma is uniform (0.3-0.75 px, mean 0.5) from fingers to free end while the bench behind has sigma ~3 px, "
                                "which limits the depth range along the strip to roughly +-7..10 mm, i.e. tilt <~25-30 deg (chord factor >= 0.87). The 04/03 along-strip scale ratio changes by 10% "
                                "from fingers to free end, so the two photos differ in this tilt by roughly 20-30 deg; which one is closer to square-on is unknown. The two normalised traces agree to "
                                "~10% in camber amplitude, so neither is grossly foreshortened."),
     camber_amplitude_relative_uncertainty=0.10, normalised_x_uncertainty=0.025,
     white_band_widening_note="the white band widens from 15.3 px to 18 px over the last third; a perspective cause would need ~18% scale change (~25 mm depth), which the uniform focus excludes -> burr or a locally bevelled cut",
     depth_of_field='strip uniformly sharp from fingers to free end (edge sigma ~0.5 px); bench behind defocused (edge sigma ~3 px)',
     other=("the cut face is assumed planar (hand-sawn); saw burr along the lower-left edge; black marker ink smeared over the face does not affect the upper edge fit (percentile filtering along the strip).")),
  normalised=dict(
     definition='visible chord: free end (0,0) -> last fully visible point at the fingers (1,0); +y = convex side of the dominant (free-end) camber hump',
     plus_y_is_image_side='upper-right (the side AWAY from the visible grey broad face)',
     **{k:v for k,v in st4.items() if k not in ('arc_px',)}, arc_px=round(st4['arc_px'],1),
     dominant_camber_note='the S is nearly antisymmetric (+2.5% / -1.8%): the choice of dominant sign is marginal; use plus_y_dir_image_uv to undo it',
     thickness_over_visible_chord=round(Tb/st4['chord_px'],4), thickness_over_visible_chord_sigma=0.003,
     sensitivity=dict(lower_edge_taken_as_measured_white_edge=dict(max_camber=st4_alt['max_camber'],x_max_camber=st4_alt['x_max_camber'],reflex_camber=st4_alt['reflex_camber'],
                      x_reflex_camber=st4_alt['x_reflex_camber'],end_slope_free_deg=st4_alt['end_slope_free_deg'],end_slope_fingers_deg=st4_alt['end_slope_fingers_deg'],inflection_x=st4_alt['inflection_x'])),
     hidden_part_note='the chord is the VISIBLE chord only; ~10% (3-20%) of the strip continues into the fingers beyond x=1, so full-chord camber values and positions differ accordingly'),
  scale=dict(px_per_mm_estimate=round(px_per_mm4,2), px_per_mm_range=[8.3,10.8],
     blade_thickness_mm=round(t_mm,2), blade_thickness_mm_sigma=0.25,
     note=("thickness = 15.3 px x 34.5 mm x (1-hidden) / 301.5 px. Dominated by the unknown hidden fraction (0.03 -> 1.70 mm, 0.20 -> 1.40 mm) and the strip length (+-6%). "
           "If the 18 px band near the free end is solid, the section is ~1.85 mm there. A saw cut not square to the surface would also inflate it."),
     handwriting_11mm_note='a blade thickness of 1.1 mm would need 37% of the strip hidden in the fingers and an 8 mm thumb nail: not supported; measured tip-section thickness is ~1.6 mm'),
  strip_reference=ref,
  overlay='p04_overlay.png')

# ================= photo 03 =================
t3=np.load(O+'p03_trace.npz'); ss3=t3['ss']
cen3=t3['center']; up3=t3['upper']; lo3=t3['lower']; sil3=t3['sil_low']
st3,r3=shape_stats(cen3[::-1])
idx3=np.unique(np.r_[np.arange(0,len(ss3),4),len(ss3)-1])[::-1]
m=np.load(O+'p03_p04_match.npz'); lin=m['lin']; quad=m['quad']
px_per_mm3=px_per_mm4/float(lin[0])
J3=dict(
  photo='03.png', image_size_wh=[868,1212],
  strip=dict(most_likely=1, confidence=0.93,
     alternatives_not_excluded=[dict(strip=2,p=0.03,why='would require the label read as 2 on the pointed bench piece to be wrong')],
     evidence=["(a) bench (in focus): exactly 6 pieces, labels 2,3,4,5,6,7 all legible -> strip 1 (tip cap) is the one in the hand",
               "(b) speckle pattern on the sawn face matches photo 04 (local correlation 0.99): same strip, same edge, same grip",
               "(c) no label visible on the held strip (seen edge-on, out of focus)",
               "(d) consistent with photos taken in strip order"],
     bench=dict(n_pieces=6, labels_legible=[2,3,4,5,6,7], arrangement='pieces regrouped into a fan rotated ~120 deg cw vs photo 02 (labels read sideways); pointed strip 2 at upper right; whole loose blade to the lower right')),
  edge_facing_camera=dict(value='root', confidence=0.9, note='same edge as photo 04 (ink pattern match); strip 1 has only the root-side sawn edge'),
  pinched_end=dict(value='right', confidence=0.55, free_end='left', note='same grip as photo 04 (the ink pattern maps the finger edge to the same place on the strip); nothing in this blurred photo adds evidence. See p04.json.'),
  visible_broad_face=dict(value='labelled', confidence=0.5, image_side='lower-left', note='linked to pinched_end exactly as in p04.json; in this photo the low-chroma silhouette is 3-7 px wider than the sawn face on the lower-left side (more oblique than 04)'),
  trace=dict(
     order='free end -> fingers', spacing_px=2.0,
     centerline_px=rl(cen3[idx3]), upper_px=rl(up3[idx3]), lower_px=rl(lo3[idx3]),
     upper_is='upper-right boundary: half-level of the blurred luminance edge (chroma half-level next to the finger), robust cubic LSQ spline',
     lower_is='upper boundary + sawn-face thickness TRANSFERRED from photo 04 (15.3 px there / local scale 1.29..1.17) along the normal; the true lower edge is not resolvable in this photo (blur + visible broad face + ink)',
     silhouette_lower_px=rl(sil3[idx3]), silhouette_lower_is='blurred low-chroma silhouette edge on the lower-left (sawn face + visible broad face/burr)',
     thickness_px=rl(t3['T'][idx3]), thickness_px_is='transferred from photo 04, not measured here',
     silhouette_width_px=rl(t3['sil_w'][idx3],1),
     centerline_sigma_px=1.2,
     upper_edge_fit_residual_px=dict(mad_sigma=round(float(t3['sig_top']),2), edge_blur_sigma_px=3.0),
     free_end_px=rl(cen3[-1]), last_fully_visible_point_px=rl(cen3[0]),
     trace_interval_note='end points chosen as the SAME physical points as the photo-04 trace via the ink-pattern landmark map (the directly detected free end agrees within 0.5 px)',
     hidden_fraction_estimate=hid, hidden_fraction_range=hid_rng, hidden_fraction_note='same grip as photo 04; see p04.json'),
  perspective=dict(
     view_quality=0.3,
     broad_face_visible=True, silhouette_minus_sawn_face_px=dict(near_fingers=3.3, middle=5.5, near_free_end=7.0),
     obliquity_deg=None, obliquity_note='not measurable reliably (blur); the lower-left silhouette excess is roughly twice that of photo 04, suggesting ~8-15 deg, increasing toward the free end',
     along_strip_scale_vs_photo04=dict(linear=rl(lin,4), quadratic_coeffs=rl(quad,6), local_scale_fingers=round(float(2*quad[0]*40+quad[1]),3), local_scale_free_end=round(float(2*quad[0]*260+quad[1]),3),
        note='s04 = 1.2305*s03 - 2.4 px (rms 1 px); the 04/03 scale ratio falls from 1.29 at the fingers to 1.17 at the free end: in this photo the free end is ~10% closer to the camera relative to photo 04, i.e. the strip is tilted about its thickness axis here; normalised x positions are distorted by up to ~0.025'),
     depth_of_field='camera focused on the bench; the strip is defocused (edge blur sigma ~3 px, ink specks merge into blobs)'),
  normalised=dict(
     definition='visible chord: free end (0,0) -> last fully visible point at the fingers (1,0); +y = convex side of the dominant (free-end) camber hump',
     plus_y_is_image_side='upper-right',
     **{k:v for k,v in st3.items() if k not in ('arc_px',)}, arc_px=round(st3['arc_px'],1),
     thickness_over_visible_chord=round(float(np.mean(t3['T']))/st3['chord_px'],4), thickness_over_visible_chord_note='transferred from photo 04, not independent'),
  scale=dict(px_per_mm_estimate=round(px_per_mm3,2), blade_thickness_mm=None, note='thickness not measurable in this photo (blur); see p04.json (1.6 +- 0.25 mm)'),
  strip_reference=ref,
  overlay='p03_overlay.png')

# ================= 03 vs 04 comparison =================
y4=np.array(st4['camber_norm'])[:,1]; y3=np.array(st3['camber_norm'])[:,1]; xs=np.array(st4['camber_norm'])[:,0]
rms=float(np.sqrt(np.mean((y4-y3)**2))); mx=float(np.abs(y4-y3).max())
# physical-point matched comparison: x03 corresponding to each x04 through the quadratic landmark map
s4=t['ss'][::-1]; s3=t3['ss'][::-1]
x4=r4['x']; x3=r3['x']                      # normalised x along each (free end first)
s3_of_s4=np.interp(s4, np.polyval(quad,np.arange(0,320,0.05)), np.arange(0,320,0.05))
x3_at=np.interp(s3_of_s4[::-1], s3[::-1], x3[::-1])[::-1]
y3_at=np.interp(x3_at, x3, r3['y'])
xs_dense=np.linspace(0,1,50); y3m=np.interp(xs_dense,x4,y3_at)
rms_m=float(np.sqrt(np.mean((np.interp(xs_dense,x4,r4['y'])-y3m)**2)))
cmp_=dict(same_strip=True, same_strip_evidence='ink-speckle pattern along the sawn face: windowed correlation 0.99 (14 windows), bench identical',
          traces_agree=True, rms_diff_norm=round(rms,5), max_abs_diff_norm=round(mx,5), rms_diff_in_px_of_photo04=round(rms*st4['chord_px'],2),
          rms_diff_norm_physical_points_matched=round(rms_m,5),
          max_camber=[st3['max_camber'],st4['max_camber']], x_max_camber=[st3['x_max_camber'],st4['x_max_camber']],
          reflex_camber=[st3['reflex_camber'],st4['reflex_camber']], x_reflex_camber=[st3['x_reflex_camber'],st4['x_reflex_camber']],
          order='[photo03, photo04]',
          note='both photos give the same S-shaped (reflexed) line: a +2.3..2.5% hump at 22% of the visible chord from the free end and a -1.7..1.8% dip at 80%. Photo 04 (sharp) is the reference; photo 03 is a blurred, more oblique cross-check and should get a low weight.')
inv=dict(
  statement=("Independent of which end is pinched (the two hypotheses differ by a 180 deg in-plane rotation of the view, which maps an S onto itself): seen as in photo 02 "
             "(labels upright, tip cap at the top and root piece at the bottom, looking down on the labelled/marker face), the part of the cut-1|2 section nearer the LEFT (sharp) end bulges AWAY from the viewer (toward the back face) and the part nearer "
             "the RIGHT (blunt) end bulges TOWARD the viewer (toward the labelled face). Only the assignment of the larger lobe (2.5% vs 1.8%) and of the hidden ~10% to the left or right end depends on pinched_end."),
  requires='edge facing the camera = root-side cut of strip 1 (confidence 0.9)',
  lobe_at_free_end_mm=round(float(st4['max_camber']*st4['chord_px']/px_per_mm4),2), lobe_at_finger_end_mm=round(float(abs(st4['reflex_camber'])*st4['chord_px']/px_per_mm4),2),
  visible_chord_mm=round(float(st4['chord_px']/px_per_mm4),1), mm_values_scale_uncertainty_rel=0.12,
  remark='this tip-cap section is nearly flat: an S of about +0.8 / -0.55 mm over a ~31 mm visible chord')
J3['handedness_invariant']=inv; J4['handedness_invariant']=inv
flags=["Photos 03 and 04 show the SAME strip (strip 1, the tip cap) from two slightly different directions; 03 is focused on the bench, 04 on the strip.",
       "Strip 1 is only ~5 mm wide at its widest in plan view (4.4-5.7 mm from photos 02/05), not 10 mm: the first marker line / cut lies ~5 mm inboard of the blade tip. The cut-1|2 section traced here is therefore ~5 mm from the tip.",
       "The section is S-shaped (reflexed) and nearly flat, not a simple C-shaped camber.",
       "Blade thickness at this section ~1.6 +- 0.25 mm; the handwritten '1.1 mm' is not explained by it (would need 37% of the strip hidden in the fingers)."]
J3['flags']=flags; J4['flags']=flags
J3['comparison_with_p04']=cmp_; J4['comparison_with_p03']=cmp_
json.dump(J3,open(O+'p03.json','w'),indent=1); json.dump(J4,open(O+'p04.json','w'),indent=1)
print('rms diff norm',rms,'max',mx,'matched',rms_m)
print({k:v for k,v in st4.items() if k!='camber_norm'}); print({k:v for k,v in st3.items() if k!='camber_norm'})
print('px/mm 04',px_per_mm4,'t mm',t_mm,'obliq',obliq)

# ================= overlays =================
def final_overlay(name, roi, z, cen, up, lo, extra, out, legend):
    curves=[(e,c) for e,c in extra]+[(up,(0,0,255)),(lo,(255,90,0)),(cen,(0,230,0))]
    overlay(name,roi,z,curves,out,pts=[(cen[-1],(0,255,255)),(cen[0],(255,255,0))])
    im=cv2.imread(O+out)
    h=24*len(legend)+10
    im[-h:,:]=(0.25*im[-h:,:]).astype(np.uint8)
    y=10
    for txt,col in legend:
        cv2.putText(im,txt,(10,im.shape[0]-y),cv2.FONT_HERSHEY_SIMPLEX,0.5,col,1,cv2.LINE_AA); y+=24
    cv2.imwrite(O+out,im); print(out,im.shape)
final_overlay('04',(330,612,625,868),5,cen,up,lo,[(lom,(255,0,255)),(sil,(0,200,255))],'p04_overlay.png',
   [('photo 04, 5x: green = centre line (camber), red = upper edge, blue = lower edge of solid face',(255,255,255)),
    ('magenta = white band edge incl. burr, orange = silhouette incl. visible broad face; circles = trace ends',(255,255,255))])
final_overlay('03',(225,495,475,700),5,cen3,up3,lo3,[(sil3,(0,200,255))],'p03_overlay.png',
   [('photo 03 (strip out of focus), 5x: green = centre line, red = upper edge (measured)',(255,255,255)),
    ('blue = lower edge (thickness transferred from photo 04), orange = blurred silhouette',(255,255,255))])

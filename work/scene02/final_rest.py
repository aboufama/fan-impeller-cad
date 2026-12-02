import cv2, numpy as np, json
from lib import *
import contextlib, io
im=load(); H,W=im.shape[:2]
BL=np.load('blades_tmp.npy',allow_pickle=True).item()
LB=np.load('loose_tmp.npy',allow_pickle=True).item()
ST=np.load('strips_tmp.npy',allow_pickle=True).item()
seps=np.load('seps.npy',allow_pickle=True).item()
polys=np.load('strip_polys.npy',allow_pickle=True).item()
c=np.load('cont_fan_final.npy')
R=np.load('tmp_rings.npy',allow_pickle=True).item()
# ---------------- blades.json
extra={
 0:dict(junction_first_note='LEFT edge of blade (counter-clockwise side) meets the hub far-silhouette (top shoulder) - this edge is the HIGH edge (+Z side, near hub top)',
        junction_last_note='RIGHT edge (clockwise side) disappears behind the hub far silhouette - LOW edge (its root is on the far wall near the open rim, hidden)',
        higher_edge='left (counter-clockwise) edge',higher_edge_evidence='by 6-fold symmetry with blades 4/5 and the blade-3 stub (root lines run from high at the counter-clockwise end to low at the clockwise end); the strip along the right edge is dark (surface turning steeply down toward the low edge)',higher_edge_confidence=0.6,
        root_attachment='hidden behind the hub (far wall); not visible'),
 1:dict(junction_first_note='UPPER edge (counter-clockwise side, HIGH) emerges from behind the hub far silhouette',
        junction_last_note='free LOWER-ROOT CORNER of the blade at (534.9,355.0): NOT a junction with the hub. A dark wedge (saw kerf / cut faces, 8 px wide at its open end, apex near (521,318)) separates this corner from the hub outline; contour indices 719-736 run around the bottom of that wedge. Lower edge within ~50 px of the corner carries black burr/ink specks.',
        higher_edge='upper (counter-clockwise) edge',higher_edge_evidence='symmetry; lower-right part of the blade is darker (turning down)',higher_edge_confidence=0.6,
        root_attachment='hidden behind the hub; lower (clockwise, low) end of the root is saw-damaged / cut free - see stub.json',damaged=True),
 4:dict(junction_first_note='LOWER-RIGHT edge (counter-clockwise side, HIGH edge) meets the hub near its bottom outline at (364.3,499.3); this edge casts a 10-15 px wide shadow on the bench to its lower right, i.e. it is raised above the bench',
        junction_last_note='UPPER-LEFT edge (clockwise side, LOW edge) crosses the hub left silhouette at (310.3,468.7) at the very bottom of the wall',
        higher_edge='lower-right (counter-clockwise) edge',higher_edge_evidence='visible root line on the near wall rises from the wall bottom at the left (8:30) to mid/upper wall at the right (6:00); cast shadow under the lower-right edge',higher_edge_confidence=0.8,
        root_attachment=dict(visible_root_line=[[309,469],[320,478],[335,485],[350,489],[368,488.5]],upper_end_on_wall=[368,488.5],lower_end_on_wall=[309,469],
            note='junction of the blade top surface with the near hub wall, read manually from an 8x zoom (+-1.5 px); the wall top (shoulder) is at v~478 and the rim at v~501 at u=368, so the high end is at roughly 40-50% of wall height below the shoulder; a dirt band lies on the blade along the root')),
 5:dict(junction_first_note='LOWER edge (counter-clockwise side, HIGH edge) meets the hub left silhouette at (279.8,413.8) = top of the side wall; this edge casts a wide (up to 40 px) shadow on the bench below it',
        junction_last_note='UPPER edge (clockwise side, LOW edge) meets the hub far silhouette at (272.9,343.4)',
        higher_edge='lower (counter-clockwise) edge',higher_edge_evidence='wide cast shadow below the lower edge; junction at the top of the wall silhouette',higher_edge_confidence=0.75,
        root_attachment='on the far-left wall, hidden behind the hub top'),
}
blades=[]
for b in BL['blades']:
    b=dict(b)
    if not b.get('removed'):
        b.update(extra[b['index']])
        rid=BL['ridges'][b['index']]
        good=rid[rid[:,2]>=2.5]
        # split into runs of adjacent stations
        runs=[];cur=[good[0]]
        for a,bb in zip(good[:-1],good[1:]):
            if np.hypot(*(bb[:2]-a[:2]))<20: cur.append(bb)
            else: runs.append(cur); cur=[bb]
        runs.append(cur)
        b['highlight_lines']=[dict(polyline=np.round(np.array(r)[:,:2],1),mean_prominence_Lstar=round(float(np.mean(np.array(r)[:,2])),1),chord_fraction_from_first_junction_side=round(float(np.mean(np.array(r)[:,3])),2)) for r in runs if len(r)>=3]
        b['highlight_note']='brightness ridges (max of L* along sections perpendicular to the blade axis, sigma 2 px): specular/shading features, NOT creases; position depends on lighting. Low confidence (0.3).'
    blades.append(b)
jdump(dict(photo='02',indexing='0..5 clockwise on screen starting from the blade whose tip is nearest the image top',hub_centre_used_for_tip=[round(float(R['C']['cx']),2),round(float(R['C']['cy']),2)],
           visible_face='the +Z faces of the blades (closed-hub side) are seen; evidence from the strips (numbered face = +Z face, strips lie as arches) suggests this face is the CONVEX side (confidence 0.6)',
           blades=blades),'blades.json')
# ---------------- loose blade
cl=LB['c']; r_i,l_i,t_i=LB['right'],LB['left'],LB['tip_i']
rid=LB['ridge']; good=rid[(rid[:,2]>=3.0)&(rid[:,1]>=856)&(rid[:,1]<=912)]
ax=LB['ax']
loose=dict(photo='02',n_points=len(cl),contour=np.round(cl,3),orientation='clockwise on screen, starts at top-most point; 1 px spacing',
    sawn_root_edge=dict(contour_index_range=[int(r_i),int(l_i)],polyline=np.round(cl[r_i:l_i+1],2),note='rough sawn edge (where the blade was cut off the hub), runs from the right root corner to the left root corner; concave: rises up to 9.95 px toward the tip relative to the corner-to-corner chord; burrs up to ~2 px'),
    moulded_edges=dict(contour_index_ranges=[[int(l_i),len(cl)-1],[0,int(r_i)]],note='left side edge, rounded tip, right side edge (smooth moulded outline)'),
    root_corner_right=np.round(cl[r_i],2),root_corner_left=np.round(cl[l_i],2),
    tip_point=dict(u=round(float(cl[t_i,0]),2),v=round(float(cl[t_i,1]),2),contour_index=int(t_i),definition='contour point farthest from the midpoint of the root chord'),
    topmost_point=np.round(cl[0],2),
    axis_dir_root_to_tip=[round(float(ax[0]),4),round(float(ax[1]),4)],length_rootchord_mid_to_tip_px=round(float(LB['Lax']),2),root_chord_px=round(float(np.hypot(*(cl[r_i]-cl[l_i]))),2),max_width_perp_axis_px=209.75,
    highlight_line=dict(polyline=np.round(good[:,:2],1),note='specular highlight ridge (max L*, sigma 2.5 px) reliable only for v=856..912 at u~394-396 (about 1/3 of the width from the left edge); a broader, weaker bright band continues up-right to about (426,800) and down to about (400,932). Shading/specular feature, not a crease.',confidence=0.4),
    face_up=dict(belief='convex face up, which is believed to be the +Z (closed-hub side) face',confidence=0.55,
        reasons=['brightness falls off on BOTH sides of a root-to-tip ridge at ~1/3 chord, and the far (right) side is the darker one with the light coming from the upper left: consistent with a convex-up arch, not a trough',
                 'a convex-up cambered blade rests stably on its two side edges; no rocking shadows/gaps are visible along the side edges (contact shadow is thin everywhere)',
                 'the numbered strips beside it lie as arches (ends dip to the bench) with the marker (+Z) face up, so the +Z face is the convex one'],
        caveat='inferred from shading only; the opposite (concave/back face up) cannot be excluded from this photo'),
    mask='mask_loose_blade.png')
jdump(loose,'loose_blade.json')
# ---------------- strips
pm=np.array([p['mean_px'] for p in ST['pitch']])
pos=np.r_[0,np.cumsum(pm)]; slope=np.polyfit(np.arange(6),pos,1)[0]
bandw=[float(np.median(seps[k]['wid'])) for k in ['12','23','34','45','56','67']]
strips=dict(photo='02',label_image='strips_label.png (values 1..7 = strip number, 0 elsewhere)',
    labels_read='handwritten numerals 1..7 read on the strips from top (tip cap) to bottom (root piece)',
    method='Union of the strips segmented by colour (white plastic + neutral dark ink), outline refined to the gradient maximum. The six cuts appear as dark (inked) bands 3-6 px wide between white faces; each band was traced by dynamic programming on L* profiles perpendicular to a hand-seeded polyline; band centre = midpoint of the two half-maximum transitions. The band CENTRELINE is used as the common boundary of neighbouring strips (true sawn edges lie within +-half a band width, ~+-2 px); white_face_limit polylines are the measurable limits of each strip\'s clean white face.',
    strips=ST['strips'],
    cut_pitch=dict(pairs=ST['pitch'],pitch_px=pm.tolist(),mean_px=round(float(pm.mean()),2),sd_px=round(float(pm.std(ddof=1)),2),
        regression_slope_px_per_cut=round(float(slope),2),cut_positions_px=np.round(pos,2).tolist(),
        note='pitch = perpendicular distance between consecutive cut centrelines (5 stations each) = strip width + gap. Strips 2..6 give 34.3, 35.4, 32.0, 34.8, 41.0 px: strip 6 is ~20% wider than the others (real: hand-marked lines are neither exactly parallel nor exactly 10 mm apart).'),
    dark_band_width_px=dict(zip(['1|2','2|3','3|4','4|5','5|6','6|7'],[round(b,2) for b in bandw])),
    scale=dict(px_per_mm_image_uncorrected=round(float(slope/10),3),px_per_mm_from_mean_pitch=round(float(pm.mean()/10),3),scatter_between_strips_percent=round(float(100*pm.std(ddof=1)/pm.mean()),1),
        note='image-plane value at the strips, pitch direction ~80 deg from +u. Bench-plane-rectified values per assumed focal length are in scale.json (3.53 px/mm along v, 3.17-3.38 px/mm along u). Assumes the laid-out strips preserve the original 10 mm cut pitch (gap = kerf).'),
    kerf=dict(inferred_kerf_plus_ink_px=round(float(np.mean(bandw)),2),inferred_upper_bound_mm=round(float(np.mean(bandw)/(slope/10)),2),
        note='The dark bands (median widths 3.2-5.9 px, mean 4.3 px = 1.2 mm) contain kerf gap + inked margins + shadow and cannot be separated at this resolution: saw-kerf loss is <= ~1.2 mm per cut, probably 0.5-1 mm. Cross-check: tip-to-root sum over the laid-out strips (cap + 5 pitches + root piece = 65.4 mm) equals the uncut loose blade (63.8 mm to the deepest point of its root cut, 66.4 mm to its root-chord midpoint) within +-2 mm, so the gaps left between strips are about equal to the kerf and the centreline pitch is the right quantity to equate to 10 mm.'),
    lie='strips lie numbered (+Z, marker) face up as arches: both ends dip to the bench (right ends of strips 4-7 show a steep, darker end zone; left ends of 5-6 a bright one), middle raised by the camber. Edge lengths measured in the image are therefore plan-view (chord-like) lengths, not arc lengths.')
jdump(strips,'strips.json')
# ---------------- stub.json
stub=dict(photo='02',
  removed_blades=[
   dict(index=2,position='3:30 o\'clock',description='No distinct protruding stub is resolved: the blade was cut almost flush with the wall on the right-hand silhouette of the hub. The wall there appears as a smooth grey shaded band (u 505-525, v 365-445).',
        cut_face_polyline=None,cut_face_candidates=dict(right_silhouette_segment=[[523.3,363.2],[523.8,379.0],[524.6,394.9]],thin_dark_line=[[503.6,436.4],[504.3,448.6]],kerf_wedge_next_to_blade1=[[521,318],[526.7,356.3],[534.9,355.0]]),
        upper_end_on_wall=None,upper_end_note='hidden on the far right of the hub (behind the shoulder), presumably where the kerf wedge beside blade 1 ends (~(521,318))',
        lower_end_on_wall=dict(u=504.3,v=448.6,confidence=0.3,note='end of the thin dark line just above the squared end of the blade-3 stub'),
        protrusion_px=dict(value=None,upper_bound=2.0,note='the right silhouette between v=364 and v=398 is straight (rms 0.23 px) and could be offset outward by a residual stub of <= ~2 px (0.6 mm); not separable from the wall')),
   dict(index=3,position='5:30 o\'clock',description='Long thin root sliver left on the lower-right hub wall: a bright ribbon 4-5 px wide (cut/top face catching light) with a 2-4 px rough dark-grey lower lip (sawn face with burrs), running from a squared upper end at ~4 o\'clock diagonally down the wall to the bottom rim at ~5:45 o\'clock and continuing ~23 px beyond the rim as a free, drooping tip.',
        cut_face_polyline=[[496.3,451.0],[490,460],[484,467],[476,474],[468,480.5],[460,486],[450,491.5],[440,497],[432,501.5],[425,506],[418,511],[412,517],[409.0,522.0]],
        cut_face_note='centreline of the bright ribbon, manual readings from 14x zooms, +-1 px',
        ribbon_hub_side_edge=[[493,448],[480,463],[470,474],[458,484],[445,491.5],[432,499],[423,504.5]],
        ribbon_outer_edge=[[500,454],[492,463],[484,470],[474,478.5],[462,487.5],[450,494],[438,500.5],[428,507]],
        squared_upper_end=[[492.9,447.9],[499.6,453.9]],
        upper_end_on_wall=dict(u=496.3,v=451.0,confidence=0.7,note='middle of the squared upper end (two black dots at (496.5,454.5)); lies roughly at mid-height of the wall'),
        lower_end_on_wall=dict(u=424.5,v=505.5,confidence=0.7,note='where the sliver crosses the bottom rim of the wall'),
        free_tip=dict(u=409.0,v=522.0,confidence=0.7),
        protrusion_px=dict(ribbon_width=4.5,ribbon_plus_rough_lip=8.0,free_tip_beyond_rim=22.7,note='radial protrusion and thickness cannot be separated; the sliver stands off the wall by roughly 1-2 mm and its tip hangs ~6.5 mm past the rim (3.5 px/mm)'),
        implied_root_geometry='root line of a blade descends from about mid-wall height at its counter-clockwise end to the open rim at its clockwise end over ~55-60 deg of circumference (same sense as the visible root of blade 4)')],
  blade1_integrity=dict(index=1,position='1:30 o\'clock',fully_intact=False,attached='probably still attached along the hidden upper (counter-clockwise) part of its root, but NOT verifiable in this photo',confidence_attached=0.5,
     statement='The 1:30 blade is NOT intact along its whole root. Its lower (clockwise, low) root corner is a free corner at (534.9,355.0), separated from the hub outline by a dark-grey, speckled wedge that opens to 8.3 px at (526.7,356.3)-(534.9,355.0) and tapers to nothing near (521,318), i.e. a ~39 px long saw kerf running up along the hub side from the corner; the edge of the blade facing the wedge is straight, like a saw cut. The lower edge of the blade carries black burr/ink specks from the corner out to about (580,333). The upper (counter-clockwise) junction with the hub at (468.2,260.5) looks normal. Whether the kerf continues around the hidden part of the root (blade completely detached and merely lying in place) cannot be decided here; in photo 05 the same gap is visible along the whole exposed length of the root, so a blade-1 silhouette that deviates from the 6-fold pattern should be expected and the blade should be down-weighted in pose/shape fitting.',
     wedge_polygon=[[521,318],[524,335],[526.7,356.3],[531,358.5],[534.9,355.0],[530,340],[524,325]],wedge_note='manual readings +-1.5 px; the wedge is INCLUDED in mask_fan (grey, low-chroma = cut plastic faces in shadow, not bench) and covered by mask_ignore',
     saw_marks_on_lower_edge=[[534.9,355.0],[545,350],[560,343],[580,333]]),
  ignore_polygons=json.load(open('ignore_polys.json')))
jdump(stub,'stub.json')
print('written blades.json loose_blade.json strips.json stub.json')

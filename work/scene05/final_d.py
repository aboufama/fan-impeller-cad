import numpy as np, cv2, json
from scipy import ndimage as ndi
from lib import *
from ell import *
from fit3d import rot, project, circles, NAMES, H_img, PP, R_FLOOR, circle_ellipse
from scale import backproject, analyse, local_scale
from azim import azimuth_of
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy'); n=len(C)
R2=lambda a:[round(float(x),2) for x in np.ravel(a)]
feats=list(np.load('hub_feats_tmp.npy',allow_pickle=True)); F={f['name']:f for f in feats}
res=np.load('fit3d_results.npy',allow_pickle=True).item()
T=np.load('final_c_tmp.npy',allow_pickle=True).item()
BASE=(1.0,True); G_UNITS=3.0
base=analyse(*BASE,G_UNITS); U=base['unit_mm']; Rm,tm,fm=base['R'],base['t'],base['f_px']; dm=base['d']; zb=base['zb']
# ---------------- hub.json
# handwriting bbox from ink pixels
reg=np.zeros((H,W),bool); reg[378:478,598:648]=True
ink=reg&(L<60)&(cv2.imread('mask_fan.png',0)>0)
lab,nl=ndi.label(ink); sizes=ndi.sum(ink,lab,range(1,nl+1))
comps=[]
for i in np.where(sizes>=6)[0]:
    ys,xs=np.where(lab==i+1); comps.append((int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()),int(sizes[i])))
comps.sort(key=lambda c:c[1])
print('ink comps',comps)
scr=[c for c in comps if c[1]<412 and c[4]>40]; txt=[c for c in comps if c[1]>=410]
bb=lambda cs:[min(c[0] for c in cs),min(c[1] for c in cs),max(c[2] for c in cs),max(c[3] for c in cs)] if cs else None
model={}
for key in ((0.7,True),(1.0,True),(1.4,True)):
    p=res[key]; f=key[0]*H_img; R=rot(p[0],p[1]); t=p[2:5]; cs=circles(p,True); d=dict(zip(NAMES,p))
    o=analyse(key[0],True,G_UNITS); u=o['unit_mm']
    nm={'recess_floor_edge':'floor_far','boss_base':'boss_base_near','boss_top_edge':'boss_top','bore':'bore','wall_silhouette_far(circle R_out at z_sil)':'sil','wall_bottom_rim':'rim','recess_top_edge':'recess_top_soft'}
    ell={}
    for k,v in nm.items():
        e=circle_ellipse(cs[v][0],cs[v][1],R,t,f); ell[k]=dict(**to_json(e),radius_model_units=round(float(cs[v][0]),3),z_model_units=round(float(cs[v][1]),3),radius_mm=round(float(cs[v][0]*u),2),z_mm=round(float(cs[v][1]*u),2))
    e=circle_ellipse(d['R_out'],0.0,R,t,f); ell['outer_radius_at_top_face_plane']=dict(**to_json(e),radius_model_units=round(float(d['R_out']),3),z_model_units=0.0,radius_mm=round(float(d['R_out']*u),2),z_mm=0.0)
    model[f'f_{key[0]}xH']=dict(f_px=round(f,1),rotation_fan_to_camera=np.round(R,6).tolist(),translation_model_units=[round(float(x),4) for x in t],mm_per_model_unit=round(u,4),translation_mm=[round(float(x*u),2) for x in t],ellipses=ell)
hub=dict(photo='05',conventions='ellipse: a>=b semi-axes px, theta_deg = major-axis direction from +u toward +v in (-90,90]; full-resolution pixels (u,v) = (column,row), pixel centres at integers',
  features=feats,
  omitted=dict(wall_bottom_lip='no flange or lip can be confirmed: the lowest ~15 px of the near-side wall is a darker grey band (v 613..628 at u 485..540) bounded above by a faint shading line; it reads as wall in shade / mould-insert patches, not as a step',
               floor_line='no thin circular line distinct from the recess edges: the single thin dark line seen on the camera side joins the crisp inner edge of the far-side step band into ONE ellipse (recess_floor_edge)',
               boss_chamfer_or_inner_step='none resolved; radial L profiles on the boss top are flat (90..92) from the bore edge to the boss edge'),
  step_directions=dict(recess='DOWN toward the centre. Evidence: the step band (drafted/rounded step wall) lies outside the floor-edge ellipse and is widest (10 px) on the side away from the camera (screen top), ~2 px on the camera side; the recess-top ellipse centre is displaced up-screen (toward projected +Z) from the floor-edge centre. Depth ~2.5 mm (2.2..2.8 over the f grid), radial run of the step ~1.7 mm.',
                       boss='UP from the recess floor (truncated cone): its shaded flank is 14.5 px wide on the camera side and 3-4 px on the far side; boss-top centre is displaced 6.8 px toward projected +Z (up-left) from the floor centre. Height above the floor ~5 mm (3.9..5.7), i.e. the boss top stands ~1.2..3.2 mm PROUD of the annular top face (reference plane = soft recess top edge, so the proud value is the least certain number).',
                       outer_wall='visible on the screen lower-right; bottom rim displaced ~16-22 px toward screen direction ~70-80 deg (down, slightly right) relative to the top-of-wall silhouette circle'),
  projected_axis=dict(plusZ_screen_direction_deg=T['per_f']['1.0']['projected_plusZ_dir_deg'],range_over_f=[T['per_f']['1.4']['projected_plusZ_dir_deg'],T['per_f']['0.7']['projected_plusZ_dir_deg']],px_per_mm_of_height=T['per_f']['1.0']['px_per_mm_of_height_at_hub'],
        note='from the coaxial-circle 3D fit; NOT equal to the minor-axis direction of the ellipses (those are ~+52 deg / -128 deg): the ellipses are nearly circular (b/a 0.95-0.97) because the camera looks almost straight down and the hub sits 215 px above the principal point, so their orientation is weakly defined'),
  model_projected_ellipses=dict(note='projections of the circles of the coaxial 3D hub model fitted to all edge sets (pinhole, principal point at image centre, free bottom-rim radius); gauge: recess floor edge radius = 26 model units; mm via the strip scale (see scale.json). For cross-checking only.',fits=model),
  dimples=dict(description='3 small round pits/marks (~4-5 px dark ring with bright halo above and below) on the recessed floor at ~120 deg spacing, radius ~0.8 of the floor-edge radius',
     centres=[dict(u=463.9,v=402.7,confidence=0.85,screen_angle_deg=-118.4,r_px=74.8),dict(u=577.3,v=470.0,confidence=0.85,screen_angle_deg=1.1,r_px=77.8),dict(u=455.6,v=534.6,confidence=0.85,screen_angle_deg=123.6,r_px=79.4)],
     azimuth_fan_deg=[round(azimuth_of(np.array(p,float),dm['z_floor'],float(np.hypot(*(backproject(np.array([p]),dm['z_floor'],Rm,tm,fm)[0]))),Rm,tm,fm)[0],1) for p in ((463.9,402.7),(577.3,470.0),(455.6,534.6))],
     pitch_radius_mm=[round(float(np.hypot(*(backproject(np.array([p]),dm['z_floor'],Rm,tm,fm)[0]))*U),2) for p in ((463.9,402.7),(577.3,470.0),(455.6,534.6))]),
  marks=dict(handwriting=dict(bbox_text=bb(txt),bbox_scribble=bb(scr),location='on the flat annular top face / shoulder at the screen right (fan azimuth about -5..35 deg), reading radially outward-rotated; a scribbled-out blob (top) followed by "11 mm" / "1.1 mm" (strokes: two short ticks and "mm"); sits directly above the wedge gap and the ccw root end of removed blade 2',
                              ink_components_bbox_u0v0u1v1_npx=comps),
             ink_dots=[dict(u=566.0,v=340.5,note='row of 4-5 small dark dots on the far shoulder next to the blade-1 ccw junction (562..575, 336..346)'),dict(u=640.4,v=455.3,note='single dot on the shoulder'),dict(u=624.3,v=574.0,note='black dot on the square end of the blade-3 stub')],
             outline_patches_on_wall=[dict(near='az ~330 deg, right-lower wall, just ccw of the stub square end',lines_px=[[632.5,547.0],[636.5,556.5]],uncertainty_px=2.0,note='short dark line across the lower wall; a second faint one ~8 px to its upper right'),
                                      dict(near='blade 4 ccw root corner (bottom wall)',lines_px=[[501.0,619.5],[504.5,629.0]],uncertainty_px=2.0,note='short dark tick; with the grey band between it and the blade-4 edge (u 480..503, v 613..628) it outlines a roughly rectangular patch at the bottom of the wall next to the ccw root end, like the mould-insert patches reported for photo 01')],
             wall_shading_line=dict(points=[[486.0,613.0],[510.0,614.5],[535.0,611.5]],note='upper boundary of the darker grey band at the bottom of the near-side wall (soft)')),
  hub_wall_tangent_lines=[dict(side='screen right flank (limb region, fan azimuth ~ -5..10 deg), wall seen almost edge-on against the bench',points=[R2(C[1059]),R2(C[1101])],n_points=43,rms_px=round(float(np.sqrt(np.mean((np.polyval(np.polyfit(C[1059:1102,1],C[1059:1102,0],1),C[1059:1102,1])-C[1059:1102,0])**2))),2),confidence=0.6,
                               note='nearly vertical; this is the wall/bottom-rim outline 1-2 px outside the top-of-wall circle, i.e. close to the right limb generator'),
                          dict(side='screen lower-left (gap between blades 4 and 5, fan azimuth 206..233 deg)',points=[R2(C[2040]),R2(C[2080])],n_points=41,confidence=0.4,note='gently curved (it is part of the far silhouette arc); chord of its straightest part; left limb generator direction should be parallel to the projected axis (~63 deg / -117 deg on screen)')],
  edge_point_file='hub_edges.npz (arrays named by feature, Nx2 full-res px; extra arrays: wall_bottom_rim_right_upper / _right_lower / _bottom, recess_floor_edge_far_step / _near_line, boss_base_near, bore_chord)')
json.dump(hub,open('hub.json','w'),indent=1)
# ---------------- stub.json
inner=np.load('stub_inner.npy'); outer=np.load('stub_outer.npy'); sl=np.load('sliver_poly.npy')
wd=np.hypot(*(inner-outer[3:-3]).T)
az=lambda pt,z,Rr: round(azimuth_of(np.array(pt,float),z,Rr,Rm,tm,fm)[0],1)
e_rim=F['wall_bottom_rim']; e_rim=np.array([e_rim['cx'],e_rim['cy'],e_rim['a'],e_rim['b'],np.deg2rad(e_rim['theta_deg'])])
e_sil=F['wall_silhouette_far']; e_sil=np.array([e_sil['cx'],e_sil['cy'],e_sil['a'],e_sil['b'],np.deg2rad(e_sil['theta_deg'])])
d_corner_rim=float(ell_dist(e_rim,np.array([[665.5,438.3]]))[0][0]); d_corner_sil=float(ell_dist(e_sil,np.array([[665.5,438.3]]))[0][0])
d_out,_=ell_dist(e_rim,outer)
wedge=C[897:1056]
stub=dict(photo='05',
 identification='Removed blades are positions 2 (~3:30) and 3 (~5:30). Blade 2 is the marked blade (strips): the hub-top handwriting sits above its ccw root end as in photo 01. Blade 3 is the whole loose blade. Azimuths below are fan-frame (ccw on screen, 0 = +u) from the baseline 3D hub fit; the 60 deg pattern (blade-4 ccw edge at 256..263, stub square end at 323, blade-1 cw corner at 19) assigns the stub band to blade 3.',
 stubs=[dict(blade_index=3,kind='protruding stub band + hanging sliver',
   cut_face_outer_polyline=np.round(outer,2).tolist(),outer_contour_index_range=[1190,1283],
   band_inner_polyline=np.round(inner,2).tolist(),
   description='Bright wedge-shaped band lying along the bottom-rim line of the wall: square-ended and 12 px wide at its screen-upper-right end, tapering to ~3.5 px at the lower-left, where it runs out into a ragged sliver that hangs ~20 px beyond the rim. The outer boundary is ragged with saw burrs (+-1.5 px). The band is brighter (L~69-88) than the shaded wall inside it (L~57-66), i.e. it is an upward-facing surface (remaining blade root / cut ledge), not the vertical wall.',
   upper_end_on_wall=dict(u=624.5,v=572.0,azimuth_fan_deg=az((622,570),-dm['H_wall'],dm['R_rim']),note='square end with a black ink dot at (624.3,574.0); corners about (614.5,566.0) inner and (625.5,569.5) outer'),
   lower_end_on_wall=dict(u=550.8,v=630.6,azimuth_fan_deg=az((544,632),-dm['H_wall'],dm['R_rim']),note='end of the band proper; the sliver continues to (529.3,649.6)'),
   protrusion_px=dict(at_upper_end=round(float(wd[:8].max()),1),median=round(float(np.median(wd)),1),at_lower_end=round(float(wd[-8:].mean()),1),sliver_beyond_rim=round(float(np.hypot(543.7-529.3,630.0-649.6)),1)),
   protrusion_mm=dict(at_upper_end=round(float(wd[:8].max()/3.75),2),median=round(float(np.median(wd)/3.75),2),sliver_beyond_rim=round(float(np.hypot(543.7-529.3,630.0-649.6)/3.75),1),note='px divided by ~3.75 px/mm (hub wall region); protrusion is measured in the image between the band inner and outer boundaries, not purely radial'),
   outer_boundary_vs_rim_ellipse_px=dict(mean=round(float(d_out.mean()),2),max=round(float(d_out.max()),2),note='signed distance of the band outer boundary from the fitted wall_bottom_rim ellipse (+ = outside)'),
   sliver_polygon=np.round(sl,2).tolist(),sliver_tip=[529.3,649.6],
   open_question='The band hugs the bottom-rim line over its whole 40 deg, including at its ccw (square) end. On the intact fan the blade root is expected to be HIGH on the wall at the ccw end (photo 01, video). Either the saw left only the lower part of the root as a ledge, or the remaining piece droops; this photo cannot decide. Do not use the stub to constrain the root line height.',
   confidence=0.6),
  dict(blade_index=2,kind='flush cut scar, no protruding stub > 2 px',
   description='Blade 2 was sawn off (nearly) flush with the wall. On the right flank of the hub (v 446..566) the fan silhouette is the wall/bottom rim itself; the only protrusion is a small bump of ~2 px at (652.3,496.7) (contour 1101..1113). Faint dark lines on the lower wall at (632.5,547)-(636.5,556.5) may belong to the scar or to a mould patch.',
   cut_face_polyline=np.round(C[1059:1186:4],2).tolist(),cut_face_contour_index_range=[1059,1185],
   upper_end_on_wall=dict(u=648.0,v=446.0,azimuth_fan_deg=az((648,446),dm['z_sil'],dm['R_out']),note='approximate: expected ccw (high) root end from the 60 deg pattern (az ~18..22), directly beside the cw root corner of blade 1 and under the handwriting; hidden in the dark wedge/kerf region'),
   lower_end_on_wall=dict(u=626.0,v=568.7,azimuth_fan_deg=az((626,568.7),-dm['H_wall'],dm['R_rim']),note='approximate: where the flank outline meets the square end of the blade-3 stub (expected cw end az ~ 325..330)'),
   protrusion_px=dict(max=2.0,typical=0.0),bump=dict(u=652.3,v=496.7,azimuth_fan_deg=az((652.3,496.7),-dm['H_wall'],dm['R_rim']),height_px=2.0),confidence=0.5)],
 blade1_integrity=dict(fully_intact_and_attached=False,confidence=0.7,
   statement='The 1:30 blade (position 1) is intact over its outer ~95 % (smooth moulded outline, contour 301..850) but is NOT attached along its whole root. Its hub-facing edge is visible as a straight edge from the wedge apex (620.5,374.9) to the clockwise root corner (665.5,438.3); between this edge and the hub shoulder there is a wedge-shaped gap up to 12 px wide whose lower half (v > ~408) shows bench-coloured brown and loose white chips. The corner lies @A@ px outside the top-of-wall circle and @B@ px outside the bottom-rim ellipse, i.e. ~4-5 mm clear of the hub. The adjoining ~37 px of the blade lower (clockwise) edge, from the corner to about (702,414), is ragged with dark specks, unlike every other moulded edge in the photo. Reading: the saw cut that removed blade 2 (whose ccw root end is directly beside this corner) ran on into the root of blade 1 and freed its clockwise ~15-20 deg of azimuth (fan azimuth ~19 -> 37..41 deg, about one third of the root); the freed corner has sprung/been bent away from the hub. The blade is still carried by the rest of its root (hidden behind the hub shoulder between (571,341) and the wedge apex).'.replace('@A@','%.0f'%d_corner_sil).replace('@B@','%.0f'%d_corner_rim),
   alternative='The upper, grey part of the wedge (v < ~405) could simply be the shaded hub wall above an intact, inclined root line; only the lower half of the gap is certainly open. In that reading ~20 % of the root is cut.',
   wedge_apex=dict(u=620.52,v=374.9,contour_index=977,azimuth_fan_deg=az((620.5,374.9),dm['z_sil'],dm['R_out'])),
   cw_root_corner=dict(u=665.5,v=438.3,contour_index=896,azimuth_fan_deg=az((665.5,438.3),-dm['H_wall'],dm['R_rim']),distance_outside_top_circle_px=round(d_corner_sil,1),distance_outside_rim_ellipse_px=round(d_corner_rim,1)),
   root_side_cut_edge=dict(contour_index_range=[896,977],polyline=np.round(C[896:978:3],2).tolist(),straightness_rms_px=round(float(np.sqrt(np.mean(((C[905:975]-C[905])@np.array([-(C[974]-C[905])[1],(C[974]-C[905])[0]])/np.linalg.norm(C[974]-C[905]))**2))),2)),
   ragged_lower_edge=dict(contour_index_range=[850,896],from_px=[702.2,413.9],to_px=[665.5,438.3]),
   gap_width_px=dict(at_v_400=6.0,at_v_420=9.5,at_v_432=12.0,note='perpendicular width of the gap between the hub shoulder edge (contour 978..1055) and the blade edge'),
   hub_side_of_gap_contour_index_range=[978,1055],
   consequence='exclude the clockwise root corner region of blade 1 (mask_ignore.png) from silhouette fitting; the corner position is not where the intact blade corner would be'))
json.dump(stub,open('stub.json','w'),indent=1)
print('corner outside sil/rim',d_corner_sil,d_corner_rim,'stub az',stub['stubs'][0]['upper_end_on_wall']['azimuth_fan_deg'],stub['stubs'][0]['lower_end_on_wall']['azimuth_fan_deg'],'wd',wd[:8].max(),np.median(wd))

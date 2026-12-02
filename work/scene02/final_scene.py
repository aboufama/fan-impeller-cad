import cv2, numpy as np, json, os, glob
from lib import *
from tiles import tiles
im=load(); H,W=im.shape[:2]
c=np.load('cont_fan_final.npy')
hub=json.load(open('hub.json')); blades=json.load(open('blades.json')); scale=json.load(open('scale.json'))
strips=json.load(open('strips.json')); loose=json.load(open('loose_blade.json')); stub=json.load(open('stub.json'))
ign=cv2.imread('mask_ignore.png',0)
# ---- overlays: fan mask tiles 4x
for f in glob.glob('overlay_fan_tile_*.png'): os.remove(f)
bb=[int(c[:,0].min())-8,int(c[:,1].min())-8,int(c[:,0].max())+8,int(c[:,1].max())+8]
tl=tiles([c],'overlay_fan_tile',bb,win=205,s=4)
# ---- strips overlay 4x
x0,y0,x1,y1=95,762,335,1032; s=4
cv=up(im,x0,y0,x1,y1,s)
cols=[(0,0,255),(0,200,0),(255,0,0),(0,200,255),(255,0,255),(255,200,0),(128,0,255)]
for st in strips['strips']:
    k=st['label']; col=cols[k-1]
    draw_poly(cv,np.array(st['contour']),x0,y0,s,col,True,1)
    for side in ('edge_tip_side','edge_root_side'):
        e=st[side]
        if e and e.get('white_face_limit') is not None:
            draw_poly(cv,np.array(e['white_face_limit']),x0,y0,s,(255,255,255),False,1)
    cx,cy=st['centroid']; cv2.putText(cv,str(k),(int((cx-x0)*s)+60,int((cy-y0)*s)+10),cv2.FONT_HERSHEY_SIMPLEX,1.0,col,2,cv2.LINE_AA)
    for nm,p in st['corners'].items(): draw_pts(cv,[p],x0,y0,s,(0,255,255),3)
    for w in st.get('width_stations_centreline',[]): draw_pts(cv,[w['at']],x0,y0,s,(255,255,0),2)
cv2.imwrite('overlay_strips_4x.png',cv)
# ---- loose blade overlay 4x
x0,y0,x1,y1=318,768,552,1032
cv=up(im,x0,y0,x1,y1,s)
cl=np.array(loose['contour'])
draw_poly(cv,cl,x0,y0,s,(0,0,255),True,1)
draw_poly(cv,np.array(loose['sawn_root_edge']['polyline']),x0,y0,s,(0,255,255),False,1)
draw_poly(cv,np.array(loose['highlight_line']['polyline']),x0,y0,s,(0,255,0),False,1)
for p in (loose['root_corner_right'],loose['root_corner_left'],[loose['tip_point']['u'],loose['tip_point']['v']]): draw_pts(cv,[p],x0,y0,s,(255,0,255),4)
cv2.imwrite('overlay_loose_blade_4x.png',cv)
# ---- full overview 2x
ov=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_LANCZOS4)
draw_poly(ov,c,0,0,2,(0,0,255),True,1)
tint=cv2.resize(ign,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST)>0
ov[tint]=(0.6*ov[tint]+0.4*np.array([255,0,255])).astype(np.uint8)
draw_poly(ov,cl,0,0,2,(0,128,255),True,1)
for st in strips['strips']: draw_poly(ov,np.array(st['contour']),0,0,2,cols[st['label']-1],True,1)
for ft in hub['features']:
    if ft.get('cx') is not None: draw_ellipse(ov,ft,0,0,2,(0,200,0),1)
for b in blades['blades']:
    if b.get('removed'): continue
    t=b['tip_point']; draw_pts(ov,[[t['u'],t['v']]],0,0,2,(255,0,255),4)
    for j in ('junction_first','junction_last'): draw_pts(ov,[[b[j]['u'],b[j]['v']]],0,0,2,(0,255,255),4)
    cv2.putText(ov,str(b['index']),(int(t['u']*2)+8,int(t['v']*2)+8),cv2.FONT_HERSHEY_SIMPLEX,0.9,(255,0,255),2,cv2.LINE_AA)
    for hl in b.get('highlight_lines',[]): draw_poly(ov,np.array(hl['polyline']),0,0,2,(0,255,0),False,1)
for rb in stub['removed_blades']:
    if rb['cut_face_polyline']: draw_poly(ov,np.array(rb['cut_face_polyline']),0,0,2,(255,255,0),False,1)
draw_poly(ov,np.array(blades['blades'][4]['root_attachment']['visible_root_line']),0,0,2,(255,255,0),False,1)
cv2.imwrite('overlay_all_2x.png',ov)
# stub overlay 8x
x0,y0,x1,y1=398,300,548,532; s=6
cv=up(im,x0,y0,x1,y1,s)
draw_poly(cv,c,x0,y0,s,(0,0,255),True,1)
r3=stub['removed_blades'][1]
draw_poly(cv,np.array(r3['cut_face_polyline']),x0,y0,s,(0,255,255),False,1)
draw_poly(cv,np.array(r3['ribbon_hub_side_edge']),x0,y0,s,(0,255,0),False,1)
draw_poly(cv,np.array(r3['ribbon_outer_edge']),x0,y0,s,(255,128,0),False,1)
draw_poly(cv,np.array(stub['blade1_integrity']['wedge_polygon']),x0,y0,s,(255,0,255),True,1)
for k,p in stub['ignore_polygons'].items(): draw_poly(cv,np.array(p,float),x0,y0,s,(255,255,255),True,1)
cv2.imwrite('overlay_stub_6x.png',cv)
# ---- scene.json
C=[f for f in hub['features'] if f['name']=='recess_top_edge'][0]
nom=scale['per_focal_length']['1.0']
files=sorted([f for f in os.listdir('.') if f.endswith(('.json','.npz')) or (f.endswith('.png') and f.startswith(('mask_','overlay_','strips_label')))])
scene=dict(photo='02',source='/home/user/fan-cad/photos/02.png',image_size=[W,H],files=files,
  hub_ellipse_centre=dict(u=C['cx'],v=C['cy'],of='recess_top_edge (circle in the plane of the flat annular top face = fan-frame z=0); other centres: recess_floor_edge (395.77,358.46), boss_base (395.35,357.74), boss_top_edge (393.64,351.14), wall_silhouette_far (397.00,361.42)'),
  approx_tilt_deg=dict(from_axis_ratio=hub['common_orientation']['tilt_from_axis_ratio_deg'],perspective_fit_f1p0_view_ray_vs_axis=nom['tilt_between_axis_and_view_ray_to_hub_deg'],perspective_fit_f1p0_optical_axis_vs_axis=nom['tilt_between_axis_and_optical_axis_deg']),
  projected_plus_Z_screen_direction=hub['common_orientation']['projected_plus_Z_screen_direction'],
  ellipse_major_axis_theta_deg=hub['common_orientation']['theta_deg'],
  axis_vanishing_point_px_f1p0=nom['axis_vanishing_point_px'],
  focal_length_hint_over_image_height=scale['focal_length_hint']['best_f_over_image_height'],
  blade_tip_points={str(b['index']):[b['tip_point']['u'],b['tip_point']['v']] for b in blades['blades'] if not b.get('removed')},
  removed_blade_positions=[2,3],present_blade_positions=[0,1,4,5],
  blade_position_clock={'0':'11:30','1':'1:30','2':'3:30 (removed)','3':'5:30 (removed)','4':'7:30','5':'9:30'},
  bench_scale_px_per_mm=dict(image_at_strips=strips['scale']['px_per_mm_image_uncorrected'],rectified_f1p0_u_v=nom['px_per_mm_at_strips_bench_plane_u_v'],hub_top_plane_f1p0_u_v=nom['px_per_mm_at_hub_top_plane_u_v']),
  key_dimensions_mm_f1p0=dict(hub_outer_diameter=nom['dims']['hub_outer_diameter_mm'],fan_tip_diameter=2*nom['tip_circle_from_consistency']['tip_radius_mm'],loose_blade_length=nom['loose_blade']['length_rootchord_mid_to_tip_mm'],loose_blade_max_width=nom['loose_blade']['max_width_mm']),
  notes=[
   'Image looks like a re-compressed video/phone frame: 8x8 block artefacts and chroma blur; bright plastic/bench edges are located to ~0.3 px, edges of shaded plastic (lower hub wall, stub) to ~1-1.5 px.',
   'Light from the top/upper-left; cast shadows fall toward +v and slightly +u. Shadows on the bench are grey (low chroma) and were excluded from mask_fan; the widest are below blade 5 and to the lower right of blade 4 and the hub.',
   'mask_ignore covers: the blade-3 root sliver on the lower-right wall, the right-hand wall silhouette (blade-2 cut scar zone), the kerf wedge and the saw-marked lower root corner of blade 1, and 3-px discs at the few contour points with Lab contrast < 9.',
   'Blade 1 (1:30) is NOT intact: its lower root corner is cut free (kerf wedge between hub and blade). It may be partly or wholly detached and displaced; down-weight or exclude it in pose/shape fitting.',
   'Hub outline = far shoulder silhouette (ellipse) + two straight side tangents converging downward by 25.6 deg + near bottom rim; the convergence implies f ~ 1.0 x image height (0.9-1.15) if the wall is a straight cylinder.',
   'Camera nadir (vanishing point of the bench normal) is near (553,908) for f = 1.0 H, i.e. the camera is almost directly above the loose blade; the hub is viewed ~28.5 deg off its axis.',
   'Step directions on the hub top: annular face -> DOWN ~1.8 mm into a recess with a sloping wall -> flat floor with 3 dimples at r ~21 mm, 120 deg apart -> UP a conical boss (base dia ~29.7 mm, top dia ~24.5 mm) whose flat top is ~2 mm ABOVE the annular face -> D-shaped bore ~6 mm.',
   'Root lines of the blades on the hub wall descend clockwise (seen from +Z): the counter-clockwise edge of every blade is the high (+Z) edge.',
   'The strips and the loose blade are cambered and stand 0-8 mm above the bench: plan-view positions carry parallax of up to ~1 mm per 3 mm of height near the strips (camera nadir is ~100 mm away), widths/pitches are robust.',
   'Briefing check: blade tips/positions, two removed neighbours and the strip numbering agree with the briefing. The strips are NOT separated by clear gaps: they abut/overlap slightly and are separated only by dark inked cut bands 3-6 px wide. Strip 6 is ~20 % wider than strips 2-5.'])
jdump(scene,'scene.json')
print(files)

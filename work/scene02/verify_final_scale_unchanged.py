import numpy as np, json, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from scale2 import *
    from scale2 import run
from pose import *
from lib import jdump
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
BL=np.load('blades_tmp.npy',allow_pickle=True).item()
cfan=np.load('cont_fan_final.npy')
pts=dict(C=R['pC'],D=R['pD'],E=R['pE'],F=R['pFn'])
ml,dl,_=O['line_left']; mr,dr,_=O['line_right']
# ---- focal-length hint from convergence of the wall silhouette lines
def angmis(vp,m,d):
    v=vp-m; v/=np.linalg.norm(v); dd=d if d@v>0 else -d
    return float(np.rad2deg(np.arcsin(np.clip(dd[0]*v[1]-dd[1]*v[0],-1,1))))
scan=[]
for fr in np.arange(0.6,1.61,0.05):
    f=fr*H
    with contextlib.redirect_stdout(io.StringIO()):
        pose,circ,rms,sol=fit_pose(f,pts)
    n=pose[2]; vp=np.array([f*n[0]/n[2]+CX0,f*n[1]/n[2]+CY0])
    scan.append((fr,angmis(vp,ml,dl),angmis(vp,mr,dr)))
scan=np.array(scan)
cost=np.hypot(scan[:,1],scan[:,2]); fbest=float(scan[np.argmin(cost),0])
ok=scan[(np.abs(scan[:,1])<1.5)&(np.abs(scan[:,2])<2.5)]
print('f scan',np.round(scan,2).tolist()); print('best',fbest,'range',ok[:,0].min() if len(ok) else None,ok[:,0].max() if len(ok) else None)
out={}
for fr in (0.7,1.0,1.4):
    with contextlib.redirect_stdout(io.StringIO()):
        out[fr]=run(fr)
# sensitivity runs at f=1.0: strip height 0 and 6 mm, loose blade height 0 / 6
with contextlib.redirect_stdout(io.StringIO()):
    s0=run(1.0,h_strip_mm=0.0); s6=run(1.0,h_strip_mm=6.0)
    l0=run(1.0,h_loose_mm=0.0); l6=run(1.0,h_loose_mm=6.0)
# ---- tip height that makes the tip radii of blades 0,4,5 most consistent
def tipfit(r):
    f=r['f_px']; p=r['pose']; pose=(p['e_x'],p['e_y'],p['n'],p['t_units']); k=r['mm_per_unit']; Ht=r['Htop_units']
    best=None
    for z in np.linspace(0,-1.3*Ht,66):
        rad=[]
        for b in BL['blades']:
            if b.get('removed') or b['index']==1: continue
            i,j=b['contour_index_range']; seg=cfan[i:j+1] if i<=j else np.vstack([cfan[i:],cfan[:j+1]])
            q=backproject(seg,f,pose,z)[0]*k; rad.append(np.hypot(q[:,0],q[:,1]).max())
        sp=np.ptp(rad)
        if best is None or sp<best[0]: best=(sp,z*k,np.mean(rad),rad)
    return dict(tip_z_mm=float(best[1]),tip_radius_mm=float(best[2]),spread_mm=float(best[0]),per_blade_0_4_5_mm=[float(v) for v in best[3]])
def clean(o):
    if isinstance(o,dict): return {str(k):clean(v) for k,v in o.items()}
    if isinstance(o,(list,tuple)): return [clean(v) for v in o]
    if isinstance(o,np.ndarray): return np.round(o,4).tolist()
    if isinstance(o,(np.floating,float)): return round(float(o),4)
    if isinstance(o,(np.integer,)): return int(o)
    return o
per_f={}
for fr,r in out.items():
    e=dict(f_px=r['f_px'],f_over_image_height=fr,
        pose=dict(R_columns_ex_ey_ez=[r['pose']['e_x'],r['pose']['e_y'],r['pose']['n']],t_mm=r['pose']['t_units']*r['mm_per_unit'],
                  note='X_cam = R X_fan + t with R = [e_x e_y e_z] (columns, camera coordinates); fan X chosen as the in-plane direction that projects closest to image +u (rotation about Z is otherwise undetermined by the hub circles); t in mm using the strip scale'),
        tilt_between_axis_and_view_ray_to_hub_deg=r['tilt_view_deg'],tilt_between_axis_and_optical_axis_deg=r['tilt_axis_vs_optical_axis_deg'],
        axis_vanishing_point_px=r['axis_vanishing_point_px'],mm_per_unit=r['mm_per_unit'],
        strip_pitch_mm=r['pitch_mm'],strip_pitch_sd_mm=r['pitch_sd_mm'],
        px_per_mm_at_strips_bench_plane_u_v=r['px_per_mm_at_strips_bench_plane_u_v'],px_per_mm_at_loose_blade_bench_plane_u_v=r['px_per_mm_at_loose_blade_bench_plane_u_v'],px_per_mm_at_hub_top_plane_u_v=r['px_per_mm_at_hub_top_plane_u_v'],
        hub_top_height_above_bench_mm_assumed=r['Htop_units']*r['mm_per_unit'],
        circle_fit_rms_px=r['rms_px'],dims=r['dims'],tip_circle_from_consistency=tipfit(r),loose_blade=r['loose_blade'],strips=r['strips'],strips_sum_tip_to_root_mm=r['strips_sum_tip_to_root_mm'])
    per_f[f'{fr:.1f}']=clean(e)
def spread(path):
    vals=[]
    for fr in ('0.7','1.0','1.4'):
        v=per_f[fr]
        for p in path: v=v[p]
        vals.append(v)
    return dict(f0p7=vals[0],f1p0=vals[1],f1p4=vals[2],spread_percent=round(100*(max(vals)-min(vals))/vals[1],2))
summary={
 'hub_outer_diameter_mm':spread(['dims','hub_outer_diameter_mm']),
 'recess_top_edge_diameter_mm':spread(['dims','recess_top_edge_diameter_mm']),
 'recess_floor_edge_diameter_mm':spread(['dims','recess_floor_edge_diameter_mm']),
 'boss_base_diameter_mm':spread(['dims','boss_base_diameter_mm']),
 'boss_top_edge_diameter_mm':spread(['dims','boss_top_edge_diameter_mm']),
 'bore_diameter_mm':spread(['dims','bore_diameter_mm']),
 'recess_floor_depth_below_top_face_mm':spread(['dims','recess_floor_depth_below_top_face_mm']),
 'boss_top_z_mm':spread(['dims','boss_top_z_mm']),
 'boss_base_z_mm':spread(['dims','boss_base_z_mm']),
 'shoulder_roundover_radius_mm_if_circular':spread(['dims','shoulder_roundover_radius_mm_if_circular']),
 'hub_wall_bottom_rim_z_mm_free_fit':spread(['dims','hub_wall_bottom_rim_z_mm_free_fit']),
 'hub_wall_bottom_rim_z_mm_r_fixed_to_far':spread(['dims','hub_wall_bottom_rim_z_mm_r_fixed_to_far']),
 'fan_tip_circle_diameter_mm_tips_at_mid_wall_height':spread(['dims','fan_tip_circle_diameter_mm_mid_wall_height_blades_0_4_5','mean']),
 'fan_tip_radius_mm_from_consistency':spread(['tip_circle_from_consistency','tip_radius_mm']),
 'fan_tip_z_mm_from_consistency':spread(['tip_circle_from_consistency','tip_z_mm']),
 'loose_blade_length_rootchord_mid_to_tip_mm':spread(['loose_blade','length_rootchord_mid_to_tip_mm']),
 'loose_blade_length_deepest_root_point_to_tip_mm':spread(['loose_blade','length_root_edge_deepest_point_to_tip_mm']),
 'loose_blade_max_width_mm':spread(['loose_blade','max_width_mm']),
 'loose_blade_root_chord_mm':spread(['loose_blade','root_chord_mm']),
 'strips_sum_tip_to_root_mm':spread(['strips_sum_tip_to_root_mm']),
}
sens=dict(strip_height_0mm_vs_6mm=dict(mm_per_unit=[s0['mm_per_unit'],s6['mm_per_unit']],hub_outer_diameter_mm=[s0['dims']['hub_outer_diameter_mm'],s6['dims']['hub_outer_diameter_mm']]),
          loose_blade_height_0mm_vs_6mm=dict(length_mm=[l0['loose_blade']['length_rootchord_mid_to_tip_mm'],l6['loose_blade']['length_rootchord_mid_to_tip_mm']],max_width_mm=[l0['loose_blade']['max_width_mm'],l6['loose_blade']['max_width_mm']]))
scale=dict(photo='02',
 method=("(1) Hub circles: sub-pixel edge points of recess_top_edge (gauge circle, z=0), recess_floor_edge, boss_base and boss_top_edge were fitted simultaneously with a perspective model of coaxial circles (pinhole, principal point at image centre, focal length f fixed): unknowns = axis direction (2), origin position (3, in units of the recess_top_edge radius) and (radius, z) of each further circle; then, with the pose fixed, (r,z) of the far wall silhouette, the bottom rim and the bore arc. "
         "(2) Bench plane = plane perpendicular to the fan axis at z = z(bottom rim): the hub is assumed to stand on its open rim and its top face to be parallel to the bench. "
         "(3) The six cut centrelines between the strips were back-projected onto a plane 3 mm above the bench (assumed mean height of the arched strips); perpendicular spacing of consecutive cuts was measured at 5 stations each; the regression slope of cumulative cut position versus cut number was set to 10 mm, which fixes mm per model unit. "
         "(4) All hub dimensions follow from the model; blade tips, loose-blade outline and strip outlines were back-projected to the stated planes. Repeated for f = 0.7, 1.0, 1.4 x image height (1124 px)."),
 nominal='f = 1.0 x image height: at this f the vanishing point of the fitted fan axis coincides with the intersection of the two measured hub side-wall silhouette lines (angular misfit +0.04 deg / +0.22 deg); see focal_length_hint',
 focal_length_hint=dict(best_f_over_image_height=fbest,plausible_range=[float(ok[:,0].min()),float(ok[:,0].max())] if len(ok) else None,
     scan_f_over_H__misfit_left_deg__misfit_right_deg=np.round(scan,2).tolist(),
     note='angle between each measured wall silhouette line and the line toward the vanishing point of the fitted axis. Valid only if the hub wall is a straight cylinder (no draft) and the right silhouette is not displaced by the blade-2 cut scar; 1 deg of line error shifts f by ~0.08 H.'),
 summary_spread_over_f=clean(summary),
 per_focal_length=per_f,
 sensitivity_at_f_1p0=clean(sens),
 uncertainty=dict(scale_1sigma_percent=2.5,
     components='strip pitch regression (6 cuts, residual sd 0.6 mm): 1.4 %; assumption gap = kerf: ~1.5 %; unknown strip height 0-6 mm above bench: +-1 %; f between 0.7 and 1.4 H changes hub and fan dimensions by +3.7/-3.1 % relative to f = 1.0 H (the hub is ~170 mm from the camera nadir, the strips ~100 mm) and loose-blade dimensions by +-2 %; within the hinted range f = 0.9-1.15 H the change is about +-1.3 %',
     heights='z values of hub features rest on centre displacements of 1-6 px and are good to about +-0.4 mm (+-0.15 px in ellipse centres, plus the f dependence listed); bottom rim z is poorly constrained (-26 to -30 mm) because only 60 deg of it is visible',
     loose_blade='outline heights of the cambered blade above the bench (0-8 mm) are unknown: length +-1.5 %, width +-1.5 %'),
 handwriting_11mm=dict(note='No single hub feature measured here is 1.1 mm: recess depth 1.8 mm, boss top +2.0 mm, boss cone height ~4.1 mm, shoulder radius ~4.2 mm, bore diameter ~6.0 mm, bore flat ~1.4 mm from the axis (low confidence), dimple circle radius 21 mm. A value of 1.1 mm would be plausible for the blade thickness (not measurable in this photo). Candidates for 11 mm at f = 1.0 H: radial width of the recessed floor ring between boss base and floor edge = (51.7-29.7)/2 = 11.0 mm; radial width of the annular rim on which the note is written, from recess top edge to the outer wall = (78.7-55.6)/2 = 11.6 mm (12.2 / 11.1 mm at f = 0.7 / 1.4 H). Neither is certain.'),
 frames=dict(bench_plane_mm='outline files use fan-frame X,Y (mm) of the point where the viewing ray meets the stated plane: origin on the fan axis, X = in-plane direction projecting closest to image +u, Y = Z x X (projects roughly toward image -v, i.e. up).'))
jdump(scale,'scale.json')
# outline files (per f)
lo={}; so={}
for fr,r in out.items():
    q=r['loose_outline_mm']; ri,li,ti=r['loose_idx']
    lo[f'{fr:.1f}']=dict(plane='3 mm above the bench',outline_xy_mm=np.round(q,3).tolist(),root_corner_right=np.round(q[ri],3).tolist(),root_corner_left=np.round(q[li],3).tolist(),tip=np.round(q[ti],3).tolist(),sawn_root_edge_index_range=[int(ri),int(li)])
    so[f'{fr:.1f}']={str(k):np.round(v,3).tolist() for k,v in r['strips_outline_mm'].items()}
jdump(dict(photo='02',note='rectified outline of the whole detached blade, same point order as loose_blade.json contour; keys = f / image height',frame=scale['frames']['bench_plane_mm'],per_focal_length=lo),'loose_blade_outline_mm.json')
jdump(dict(photo='02',note='rectified strip outlines (keys "1".."7", same point order as strips.json contours) and cut centrelines (keys "<n>_edge_tip_side" / "<n>_edge_root_side"); plane 3 mm above the bench; keys = f / image height',frame=scale['frames']['bench_plane_mm'],per_focal_length=so),'strips_outline_mm.json')
np.save('scale_final_tmp.npy',dict(out=out,fbest=fbest),allow_pickle=True)
for k,v in summary.items(): print(k,v)
print('sens',clean(sens))
for fr in ('0.7','1.0','1.4'): print(fr,per_f[fr]['tip_circle_from_consistency'],per_f[fr]['hub_top_height_above_bench_mm_assumed'])

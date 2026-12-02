# merge edges_core.json + measurement side files into the final edges.json (atomic)
from snaplib import *
import json, time
core=json.load(open(OUT+'edges_core.json')); fm=json.load(open(OUT+'fillet_meas.json')); sw=json.load(open(OUT+'scar_wedge_meas.json'))
hub=json.load(open(SCENE+'hub.json')); scene=json.load(open(SCENE+'scene.json'))
PL={d['name']:d for d in core['polylines']}
far=[f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
def ell_dist(e,P):
    th=np.deg2rad(e['theta_deg']); ct,st=np.cos(th),np.sin(th); x=(P[:,0]-e['cx'])*ct+(P[:,1]-e['cy'])*st; y=-(P[:,0]-e['cx'])*st+(P[:,1]-e['cy'])*ct
    return (np.hypot(x/e['a'],y/e['b'])-1)*0.5*(e['a']+e['b'])
# consistency of the hub-over-blade traces with the far-silhouette ellipse of hub.json
for nm,d in PL.items():
    if d['class']!='hub_over_blade': continue
    r=ell_dist(far,np.array(d['points']))
    d['vs_hub_json_wall_silhouette_far_px']=dict(mean=round(float(r.mean()),2),rms=round(float(np.sqrt((r**2).mean())),2),min=round(float(r.min()),2),max=round(float(r.max()),2),note='signed distance from the fitted ellipse (+ = outside)')
# root geometry summary (model dependent)
def wc(name):
    w=PL[name]['derived_wall_coords']; ok=np.array(w['well_conditioned']); return np.array(w['azimuth_fan_deg'])[ok],np.array(w['depth_below_top_of_wall_circle_mm'])[ok]
ell=hub['model_projected_ellipses']['fits']['f_1.0xH']['ellipses']; mmu=scene['baseline_pose']['mm_per_model_unit']
Rout=ell['wall_silhouette_far(circle R_out at z_sil)']['radius_mm']; zsil=ell['wall_silhouette_far(circle R_out at z_sil)']['z_mm']; zrim=ell['wall_bottom_rim']['z_mm']
wall_h=zsil-zrim
root={}
for nm,b in (('stub3_band_inner',3),('root_line_blade4',4)):
    az,dp=wc(nm); k=np.polyfit(az,dp,1)       # mm per deg (negative: depth grows clockwise)
    slope=abs(k[0]); inc=np.rad2deg(np.arctan(slope*180/np.pi/Rout))
    az_rim=(wall_h-k[1])/k[0]
    root['blade%d'%b]=dict(source_polyline=nm,ccw_high_end=dict(azimuth_fan_deg=round(float(az.max()),1),depth_below_top_of_wall_circle_mm=round(float(dp[np.argmax(az)]),1),depth_fraction_of_wall_height=round(float(dp[np.argmax(az)]/wall_h),2)),
        cw_end_of_measured_part=dict(azimuth_fan_deg=round(float(az.min()),1),depth_below_top_of_wall_circle_mm=round(float(dp[np.argmin(az)]),1)),
        depth_gradient_mm_per_deg=round(float(slope),3),inclination_to_plane_normal_to_axis_deg=round(float(inc),1),
        azimuth_where_fitted_line_reaches_bottom_rim_deg=round(float(az_rim),1),azimuth_span_ccw_end_to_rim_deg=round(float(az.max()-az_rim),1))
t3=np.mean(PL['wall_tick_b3']['derived_wall_coords']['azimuth_fan_deg']); t4=np.mean(PL['wall_tick_right_of_b4']['derived_wall_coords']['azimuth_fan_deg'])
root['pattern_check']=dict(ccw_root_end_azimuth_blade3_minus_blade4_deg=round(root['blade3']['ccw_high_end']['azimuth_fan_deg']-root['blade4']['ccw_high_end']['azimuth_fan_deg'],1),
    axial_witness_line_azimuth_deg={'near_blade3':round(float(t3),1),'near_blade4':round(float(t4),1),'difference':round(float(t3-t4),1)},
    witness_line_offset_ccw_of_root_end_deg={'blade3':round(float(t3-root['blade3']['ccw_high_end']['azimuth_fan_deg']),1),'blade4':round(float(t4-root['blade4']['ccw_high_end']['azimuth_fan_deg']),1)})
root['assumptions']=('baseline pose of scene05 (f = 1.0 x H, R_out = %.2f mm, top-of-wall circle at z = %.2f mm, bottom rim at z = %.2f mm -> wall height %.1f mm below that circle); points assumed ON the cylinder R_out. '
    'The near-side wall is strongly foreshortened (about 0.5-0.7 px per mm of height), so +-1 px = +-1.5..2 mm and the wall height itself ranges 21.5..29.6 mm over f = 0.7..1.4 x H: treat depths as +-3.5 mm and prefer the depth FRACTIONS and azimuths.')%(Rout,zsil,zrim,wall_h)
core['root_geometry_derived']=root
core['measurements']=dict(
  root_transition_widths=dict(stub3_inner_10_90_width_px=fm['stub3_inner_10_90_width_px'],reference_sharp_edge_10_90_width_px=fm['reference_sharp_edge_10_90_width_px'],
     interpretation='stub-3 face -> wall transition is 4.1-5.4 px wide (10-90 %) against 1.2-2.2 px for sharp occluding edges nearby: a steep ~1.5 px step followed by a 3-4 px soft ramp on the wall side. Compatible with a small concave root fillet or with light reflected from the stub onto the wall; no outline of a pad or thickening is visible.',
     root4_valley=fm['root4_valley'],root4_interpretation='blade-4 root line is a thin dark crease (FWHM 1.5-2.75 px, 0.4-0.7 mm) between wall (L 73-80) and blade face (L 83-86), with a 2-3 px bright strip on the blade side at 430<u<455: fillet radius, if any, <= ~3 px (<= 0.8 mm); no pad/thickening.'),
  stub3_band_width_px=fm['stub3_band_width_px'],
  root_lines_image_shape={'stub3_band_inner':fm['stub3_band_inner_line'],'root_line_blade4':fm['root_line_blade4_line']},
  kerf_wedge=dict(outline='closed by silhouette polylines kerf_wedge_blade_side (contour 896..977) and kerf_wedge_hub_side (978..1055); apex at their junction, mouth open toward the bench between their lower ends',
     midline_colour=sw['wedge_midline'],colour_references=sw['refs'],
     interpretation='left side = hub shoulder outline (bright, in front); right side = straight root-side edge of blade 1. Interior along the mid-line: v < ~390 light grey (L 54-68, b 6-7) = shaded plastic, i.e. closed (wall or remaining root material); v 392..420 dark neutral (L 42-46, b 4.5-7; bench has b 15-17, ink b -1) = ink-blackened sawn surface / deep shadow, not bench; v > ~423 (width 12-17 px) L 47-50, b 9-11 = trending toward bench colour with white chips: open gap. So the blade-1 root is certainly detached only over the lowest ~1/3 of the wedge length.'),
  blade2_scar=dict(interior_root_line=None,note='blade 2 was sawn flush and its root lies on the right LIMB of the hub (seen edge-on), so no root line can be traced inside the silhouette. Evidence: ragged silhouette with whitish burrs between v 452 and 500 (strip 2-3 px wide, +2..5 L) and a 2 px bump at (652.3,496.7); below v 500 the wall band is uniform (L 56-60) up to 1 L. See silhouette polyline scar2_flush_cut_outline.',right_flank_profiles=sw['right_flank_profiles']))
core['distractors'].append(dict(label='faint lighter strip along the right-flank silhouette (burrs of the blade-2 cut above v 500; below it <= 1 L, probably sharpening halo)',contour_index_range=[1059,1160],note='not traceable as an edge'))
def hsum(b):
    ds_=[d for d in core['polylines'] if d['class']=='hub_over_blade' and d['blade']==b]
    inv=[x for x in core.get('hub_outline_invisible_parts',[]) if x['blade']==b]
    return ('hub is in front; outline measured where a sharp step exists: '+', '.join('%s (%d px, %s)'%(d['name'],d['n_points'],d.get('polarity','')) for d in ds_)+
            '; NOT measurable (no contrast) over '+', '.join('%d px from (%.0f,%.0f) to (%.0f,%.0f)'%(x['length_px'],*x['from_px'],*x['to_px']) for x in inv))
def rsum(b):
    ds_=[d for d in core['polylines'] if d['class']=='rim_face' and d['blade']==b]
    return '; '.join('%s: %d px long, band width median %.1f px (range %.1f..%.1f)'%(d['name'],d['n_points'],d['band_width_px_median'],*d['band_width_px_range']) for d in ds_)
core['per_blade']={
 '0':dict(root_line=None,root_line_note='not visible (far side, hidden behind the hub)',blade_over_hub=None,hub_over_blade=hsum(0),rim_face='ccw (screen-left) edge: '+rsum(0)),
 '1':dict(root_line=None,root_line_note='not visible (hidden behind the hub); the cw part of the root region is cut open (kerf wedge)',blade_over_hub=None,hub_over_blade=hsum(1),rim_face='ccw (screen upper-left) edge: '+rsum(1),kerf_wedge='silhouette polylines kerf_wedge_hub_side / kerf_wedge_blade_side / blade1_ragged_lower_edge; see measurements.kerf_wedge'),
 '2':dict(removed=True,root_line=None,cut_scar='flush cut on the right limb, only the silhouette outline (scar2_flush_cut_outline); no interior line measurable'),
 '3':dict(removed=True,root_line='upper-face root line = stub3_band_inner (%d px, sigma 0.6)'%PL['stub3_band_inner']['n_points'],cut_scar='stub3_band_inner (inner outline), stub3_band_outer (silhouette), stub3_square_end (ccw end), stub3_sliver (silhouette)',other='wall_tick_b3, patch_b3_left'),
 '4':dict(root_line='upper-face root line root_line_blade4 (%d px) from the cw junction (411.5,591.5) to the ccw root corner (481.5,620.8); its low (cw) end is hidden behind the hub'%PL['root_line_blade4']['n_points'],blade_over_hub='blade4_edge_over_wall (%d px: ccw edge between root corner and rim crossing)'%PL['blade4_edge_over_wall']['n_points'],hub_over_blade=None,rim_face='ccw (screen-right) edge: '+rsum(4),other='wall_line_right_of_b4, wall_tick_right_of_b4'),
 '5':dict(root_line=None,root_line_note='not visible (far side)',blade_over_hub=None,hub_over_blade=hsum(5),rim_face='ccw (screen-lower) edge: '+rsum(5))}
core['findings']=[
 'Rim bands exist only on the counter-clockwise (raised) edges of all four blades (4.7-7.2 px wide = 1.3-1.9 mm at 3.75 px/mm) and never on the clockwise (low) edges: the edge face of a raised edge faces outward-and-up and is visible from above, width ~ thickness x sin(local pitch).',
 ('The blade root does not start at the shoulder: its ccw (high) end sits about one third of the way down the wall (blade 3: %.1f mm, blade 4: %.1f mm below the top-of-wall circle, +-3.5 mm, wall height %.1f mm below that circle in the baseline pose) and the upper-face root line descends clockwise at %.0f / %.0f deg to the plane normal to the axis (blade 3 / blade 4), reaching the bottom rim %.0f deg (blade 3, observed) / %.0f deg (blade 4, extrapolated behind the hub) of azimuth clockwise of its high end. The ccw root ends of blades 3 and 4 are %.1f deg apart.'
   %(root['blade3']['ccw_high_end']['depth_below_top_of_wall_circle_mm'],root['blade4']['ccw_high_end']['depth_below_top_of_wall_circle_mm'],wall_h,root['blade3']['inclination_to_plane_normal_to_axis_deg'],root['blade4']['inclination_to_plane_normal_to_axis_deg'],root['blade3']['azimuth_span_ccw_end_to_rim_deg'],root['blade4']['azimuth_span_ccw_end_to_rim_deg'],root['pattern_check']['ccw_root_end_azimuth_blade3_minus_blade4_deg'])),
 ('Two axial witness lines on the wall (wall_tick_b3 at az %.1f, wall_tick_right_of_b4 at az %.1f) are %.1f deg apart and lie %.1f / %.1f deg ccw of the ccw root ends of blades 3 / 4; each runs parallel to the axis over the middle of the wall, and with a faint circumferential line at the root-top level they outline a mould-insert patch. They repeat with the blade pitch, so they are moulded features, not damage.'
   %(t3,t4,t3-t4,root['pattern_check']['witness_line_offset_ccw_of_root_end_deg']['blade3'],root['pattern_check']['witness_line_offset_ccw_of_root_end_deg']['blade4'])),
 'The stub of blade 3: its INNER outline is the root line (high at the square ccw end, at the rim at the cw end); its OUTER outline is the sawn edge, which projects ~2 px outside the bottom-rim line along its whole length (a roughly axial saw cut hugging the hub). This answers the open question in scene05/stub.json: the band does not hug the rim at its ccw end, only its outer edge does.',
 'The rounded hub shoulder darkens gradually toward its outline (limb darkening, about 1 L/px over 4-6 px, on the HUB side). The outline over a far-side blade is a sharp step only where the blade behind differs in brightness (blade 1: 52 of 61 px, blade 5: 49 of 99 px, blade 0: 22 of 132 px); elsewhere it is invisible. The gradient maximum of the shading ramp lies 2.5-3.8 px INSIDE the outline: an edge detector started inside the hub locks onto it (an earlier pass of this task did; caught by comparison with the hub.json ellipse and corrected).',
 ('Handwriting "11 mm": it sits above the ccw root end of removed blade 2; the drop from the top of the wall to the ccw (high) root end measured here on blades 3 and 4 (%.1f / %.1f mm below the top-of-wall circle, about 4 mm more from the top face, +-3.5 mm) is a dimension of that size at that place. Unconfirmed; the scene05 verifier lists other candidates (annular face width ~11.7 mm, boss top radius ~11.8 mm, 1.1 mm thickness).'
   %(root['blade3']['ccw_high_end']['depth_below_top_of_wall_circle_mm'],root['blade4']['ccw_high_end']['depth_below_top_of_wall_circle_mm']))]
core['notes']['scene_inputs_loaded_fresh']={k:time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(os.path.getmtime(SCENE+k))) for k in ('mask_fan.png','contour_fan.json','hub.json','hub_edges.npz','blades.json','stub.json','scene.json')}
core['notes']['verify_report_present']=os.path.exists(SCENE+'verify_report.json')
core['notes']['verifier_replacements_seen']=sorted(f for f in os.listdir(SCENE) if f.endswith('.orig'))
core['notes']['generated']=time.strftime('%Y-%m-%d %H:%M:%S')
core['notes']['reproduce']='run_all.sh: edges1.py (sub-pixel Canny, L s1.0/s2.0 + LCN s1.2/s2.5) -> ridges1.py (Steger lines s1.2/s2.0) -> cands.py -> rim1.py -> build.py (seeds chosen by inspection of zoomed tiles, snapped to gradient maximum / line centre along normals) -> final.py -> fillet.py -> scar_wedge.py -> finalize.py -> ov_final.py'
atomic_json(OUT+'edges.json',core)
print(json.dumps(root,indent=1)); 
for nm,d in PL.items():
    if d['class']=='hub_over_blade': print(nm,d['n_points'],d['vs_hub_json_wall_silhouette_far_px'])
print('polylines',len(core['polylines']),'distractors',len(core['distractors']))

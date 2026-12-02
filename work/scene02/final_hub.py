import cv2, numpy as np, json
from lib import *
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from hub3 import TH, RHO
    from hub1 import fit_ring
im=load()
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
B=np.load('tmp_bore.npy',allow_pickle=True).item()
BR=np.load('tmp_bore_ring.npy',allow_pickle=True).item()
c=np.load('cont_fan_final.npy')
def E(e): return {k:round(float(e[k]),3) for k in ('cx','cy','a','b','theta_deg')}
def stats(e,p):
    d=ell_dist(np.asarray(p,float),e)
    return dict(n_points=int(len(p)),rms_px=round(float(np.sqrt(np.mean(d**2))),3),arc_coverage_deg=arc_coverage(np.asarray(p,float),e))
feats=[]; edges={}
far=np.vstack([O['far1'],O['far2']])
f=dict(name='wall_silhouette_far',description='Occluding outline of the hub body on the side away from the camera = rounded top shoulder seen against bench/blades. Points are the mask contour between blade junctions (two arcs: 9:30-10:30 and 12-1 o\'clock). Primary fit constrained to the common axis ratio/orientation of the full-circle fits (recess_floor_edge, boss_base); the free 5-parameter fit is given in fit_free. Not a single physical circle (silhouette of a rounded shoulder) but indistinguishable from one here; continued around the near side this ellipse coincides with the visible boundary between the bright shoulder and the shaded side wall.',
       **E(O['e_far']),**stats(O['e_far'],far),confidence=0.8,is_sharp_edge=True,fit_type='constrained (rho,theta fixed)',fit_free=dict(**E(O['e_far_un']),**stats(O['e_far_un'],far)))
feats.append(f); edges['wall_silhouette_far']=far
botp=np.vstack([O['bot'],O['rarc']])
feats.append(dict(name='wall_bottom_rim',description='Lower (open-end) edge of the hub side wall on the camera side, where it meets the bench/shadow. Mask-contour points on two short arcs: bottom (u 368-419, v 501-504) and lower right (u 507-523, v 402-446); the rest is hidden by blade 4, the blade-3 stub and shadow. Constrained fit (rho,theta fixed). The right arc borders the blade-2 scar and may be biased; no separate flange/lip is visible (wall_bottom_lip: none seen).',
       **E(O['e_bot']),**stats(O['e_bot'],botp),confidence=0.4,is_sharp_edge=True,fit_type='constrained (rho,theta fixed)'))
edges['wall_bottom_rim']=botp
feats.append(dict(name='shoulder_inner',description='NOT MEASURABLE as an edge: the flat annular face and the inner part of the rounded shoulder are uniformly bright (L*~91); brightness only starts to fall about 10 px inside the far/side silhouette (at a ~118 px on an ellipse concentric with recess_top_edge). No ellipse reported.',
       cx=None,cy=None,a=None,b=None,theta_deg=None,n_points=0,rms_px=None,arc_coverage_deg=0,confidence=0.0,is_sharp_edge=False,approx_a_where_brightness_starts_to_drop_px=118))
C=R['C']; feats.append(dict(name='recess_top_edge',description='Inner edge of the flat annular top face = TOP of the step DOWN into the central recess. Measured only on the far/left half (screen angles 150-330 deg) where the shaded sloping step wall (up to 8 px wide at ~11 o\'clock) separates it from the floor edge. On the near side the (sloping) step wall faces the light, is as bright as the annular face and shows NO edge: there the ellipse is an extrapolation (it runs ~4 px outside the thin dark line). Constrained fit. Step goes DOWN toward the centre: the far wall of the step is visible and shaded, the near wall is hidden, and the floor ellipse centre is displaced toward the projected -Z direction.',
       **E(C),**stats(C,R['pC']),confidence=0.8,is_sharp_edge=True,fit_type='constrained (rho,theta fixed)'))
edges['recess_top_edge']=R['pC']
D=R['D']; feats.append(dict(name='recess_floor_edge',description='BOTTOM of the step = outer edge of the recessed floor. Sharp over the full 360 deg: on the far side it is the junction of the shaded step wall with the floor, on the near side it is the inner flank of the thin dark circular line (crevice where the floor meets the lit, foreshortened near step wall). Free 5-parameter fit (defines, with boss_base, the common orientation and axis ratio).',
       **E(D),**stats(D,R['pD']),confidence=0.95,is_sharp_edge=True,fit_type='free',fit_constrained=dict(**E(R['Dc']))))
edges['recess_floor_edge']=R['pD']
feats.append(dict(name='floor_line',description='The thin dark circular line seen on the near side (about 4 to 8 o\'clock) is NOT a separate feature: its centre lies 0.5-1 px outside recess_floor_edge and it is interpreted as the dark crevice at the foot of the near-side step wall, i.e. the same circle as recess_floor_edge. Use recess_floor_edge.',
       same_as='recess_floor_edge',cx=None,cy=None,a=None,b=None,theta_deg=None,n_points=0,rms_px=None,arc_coverage_deg=0,confidence=0.5,is_sharp_edge=True))
Ee=R['E']; feats.append(dict(name='boss_base',description='Where the central boss rises UP from the recessed floor (foot of its conical side wall). The cone wall is a shaded band up to 12 px wide on the near side and vanishes (tangent to boss_top_edge) on the far side: the boss is a frustum that rises toward the camera. Free fit over 360 deg.',
       **E(Ee),**stats(Ee,R['pE']),confidence=0.95,is_sharp_edge=True,fit_type='free',fit_constrained=dict(**E(R['Ec']))))
edges['boss_base']=R['pE']
F=R['Fn']; feats.append(dict(name='boss_top_edge',description='Outer edge of the flat top face of the boss (top of the conical side). Edge points from the near/side arc (bright top face against shaded cone); constrained fit. On the far side this ellipse touches boss_base (cone wall just hidden). Its centre is displaced 5.3 px toward projected +Z relative to recess_top_edge: the boss top stands slightly ABOVE the annular top face. No separate chamfer or inner step resolved on the boss top.',
       **E(F),**stats(F,R['pFn']),confidence=0.8,is_sharp_edge=True,fit_type='constrained (rho,theta fixed)',fit_all_around_constrained=dict(**E(R['Fa']))))
edges['boss_top_edge']=R['pFn']
eb=B['e_up']
feats.append(dict(name='bore',description='Shaft hole. Dark region is D-SHAPED: a round arc on the far side (fitted here, constrained ellipse, 135 deg) closed on the near side by a straight chord from (387.0,356.2) to (401.1,354.1) (line angle -8 deg, rms 0.26 px), 4.0 px (0.44 b) from the fitted centre. The straight edge is slightly concave rather than convex, so it is read as a D-flat of the bore (flat on the camera side), not as the round near rim; low confidence because the hole is only 20 px wide and wall parallax is unresolved. Interior is uniform brown-grey (L*~47-55) like shadowed bench: probably a through hole (see-through likely, not certain).',
       **E(eb),**stats(eb,B['p_up']),confidence=0.5,is_sharp_edge=True,fit_type='constrained (rho,theta fixed), far arc only',shape='D-shaped (flat toward camera side)',see_through='probably',
       flat_chord=[[387.0,356.2],[401.1,354.1]],free_fit_of_whole_dark_region=dict(**E(B['e_free'])),dark_region_bbox=[383.6,342.0,403.7,356.3]))
edges['bore']=B['p_up']; edges['bore_dark_region_contour']=B['contour']; edges['bore_flat']=B['flat']
if BR['e'] is not None:
    feats.append(dict(name='bore_outer_ring',description='Faint ring of weak edges around the bore (possible chamfer / raised lip / countersink). Partial, noisy, centre offset 3 px from the bore fit: low confidence.',
       **E(BR['e']),**stats(BR['e'],BR['p']),confidence=0.25,is_sharp_edge=False,fit_type='constrained (rho,theta fixed)'))
    edges['bore_outer_ring']=BR['p']
ml,dl,rl=O['line_left']; mr,dr,rr=O['line_right']
def linepair(p):
    m=p.mean(0); u,s,vt=np.linalg.svd(p-m); d=vt[0]; t=(p-m)@d
    return [np.round(m+d*t.min(),2).tolist(),np.round(m+d*t.max(),2).tolist()]
hub=dict(photo='02',features=feats,
  common_orientation=dict(theta_deg=round(float(TH),3),axis_ratio_b_over_a=round(float(RHO),5),tilt_from_axis_ratio_deg=round(float(np.rad2deg(np.arccos(RHO))),2),
        projected_plus_Z_screen_direction=[round(float(np.sin(np.deg2rad(TH))),4),round(float(-np.cos(np.deg2rad(TH))),4)],
        note='theta and axis ratio = mean of the two free full-circle fits (recess_floor_edge: -18.82 deg / 0.8912; boss_base: -18.24 deg / 0.8964). +Z (out of the closed face) projects along the minor axis toward the upper left: higher features are displaced toward (-0.318,-0.948).'),
  side_wall_tangent_lines=dict(
        left=dict(points=linepair(O['left']),through=np.round(ml,2).tolist(),direction=np.round(dl,4).tolist(),angle_deg=round(float(np.rad2deg(np.arctan2(dl[1],dl[0]))),2),rms_px=round(rl,3),n_points=int(len(O['left'])),confidence=0.7,note='hub side-wall silhouette between the blade-5 lower junction and the blade-4 upper junction'),
        right=dict(points=linepair(O['right']),through=np.round(mr,2).tolist(),direction=np.round(dr,4).tolist(),angle_deg=round(float(np.rad2deg(np.arctan2(dr[1],dr[0]))),2),rms_px=round(rr,3),n_points=int(len(O['right'])),confidence=0.45,note='right silhouette v=364..398; lies in the blade-2 scar zone (mask_ignore): may include a slightly protruding cut root'),
        intersection_px=[555.6,910.7],note='The two lines converge downward by 25.6 deg; their intersection is an estimate of the vanishing point of the fan axis and matches the pose fit for f ~ 1.0 x image height (see scale.json).'),
  dimples=[dict(u=369.8,v=304.1,confidence=0.7),dict(u=463.3,v=361.1,confidence=0.7),dict(u=352.9,v=409.6,confidence=0.6)],
  dimples_note='three small round dimples (ejector/gate marks) on the recessed floor, ~4 px diameter, 120 deg apart; centres from darkness centroid, +-1 px',
  other_marks=dict(
        handwriting=dict(bbox_uv=[484,286,506,368],text_reading='scribbled-out mark then "11mm" or "1.1mm", written radially on the annular top face at ~2-3 o\'clock; occludes nothing geometric but must be excluded from edge fits of the annulus',confidence=0.6),
        dark_specks=[[359.0,341.5],[428.5,344.5],[350.0,380.0],[456,256],[463,258],[481,268],[520,348]],dark_specks_note='black dirt/ink specks (not geometry); manual readings +-1 px',
        faint_outline_on_wall=dict(polygon=[[369,488],[381,488],[392,503],[366,500]],note='darker trapezoid on the near wall just counter-clockwise of blade 4 root, bounded on the right by a faint light dotted line from (381,488) to (392,503); either a cast shadow of blade 4 or a moulded outline. Manual reading +-1.5 px',confidence=0.4),
        thin_dark_line_on_right_wall=dict(points=[[503.6,436.4],[504.3,448.6]],note='thin dark line on the wall just above the squared end of the blade-3 stub; possibly the low end of the blade-2 cut scar or a mould line',confidence=0.3)),
  notes='Light comes from the top/upper-left of the image. Step directions: annular face -> DOWN into recess (floor ~1.8 mm lower); recess floor -> UP conical boss whose flat top is ~2 mm ABOVE the annular face (values for f = 1.0 H, see scale.json). The flat annular face runs without a visible edge into the rounded shoulder.')
jdump(hub,'hub.json')
np.savez('hub_edges.npz',**{k:np.asarray(v,float) for k,v in edges.items()},side_line_left=O['left'],side_line_right=O['right'])
# overlay 4x
x0,y0,x1,y1=255,225,545,525; s=4
cv=up(im,x0,y0,x1,y1,s)
cols=[(0,0,255),(0,200,0),(255,0,0),(0,255,255),(255,0,255),(255,128,0),(0,128,255),(128,255,0)]
i=0
for ft in feats:
    if ft.get('cx') is None: continue
    col=cols[i%len(cols)]; i+=1
    draw_ellipse(cv,ft,x0,y0,s,col,1,n=2000)
    cv2.putText(cv,ft['name'],(8,20+18*i),cv2.FONT_HERSHEY_SIMPLEX,0.5,col,1,cv2.LINE_AA)
for k,p in edges.items():
    if k in ('bore_dark_region_contour','bore_flat','bore_outer_ring'): continue
    draw_pts(cv,p[::3],x0,y0,s,(255,255,255),1)
for (mm,dd) in ((ml,dl),(mr,dr)):
    draw_poly(cv,np.array([mm-dd*60,mm+dd*60]),x0,y0,s,(255,0,255),False,1)
for d in hub['dimples']: cv2.circle(cv,(int((d['u']-x0+0.5)*s),int((d['v']-y0+0.5)*s)),10,(0,165,255),1,cv2.LINE_AA)
cv2.imwrite('overlay_hub_ellipses_4x.png',cv)
x0,y0,x1,y1=340,300,450,410; s=10
cv=up(im,x0,y0,x1,y1,s)
for ft,col in zip([f_ for f_ in feats if f_['name'] in('boss_base','boss_top_edge','bore')],[(255,0,0),(0,255,255),(255,0,255)]):
    draw_ellipse(cv,ft,x0,y0,s,col,1,n=2000)
draw_poly(cv,B['contour'],x0,y0,s,(0,255,0),True,1)
draw_poly(cv,np.array(hub['features'][8]['flat_chord']) if hub['features'][8]['name']=='bore' else np.zeros((2,2)),x0,y0,s,(0,0,255),False,1)
cv2.imwrite('overlay_boss_bore_10x.png',cv)
print('hub.json written; features:',[f_['name'] for f_ in feats])

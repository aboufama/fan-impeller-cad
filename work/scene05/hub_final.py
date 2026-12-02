import numpy as np, cv2, json
from scipy import ndimage as ndi
from hub2 import *
from strip import strip
import fit3d
np.set_printoptions(linewidth=250,precision=2,suppress=True)
pts=dict(np.load('tmp_pts2.npz'))
C=np.load('cont_fan_final.npy')
feats=[]; edges={}
def stats(e,P,thr=None):
    d,t=ell_dist(e,P)
    return dict(n_points=int(len(P)),rms_px=round(float(np.sqrt(np.mean(d**2))),3),arc_coverage_deg=int(coverage_deg(t)))
def add(name,desc,e,P,conf,sharp,**kw):
    f=dict(name=name,description=desc,**to_json(e),axis_ratio=round(float(e[3]/e[2]),4),**stats(e,P),confidence=conf,is_sharp_edge=sharp,**kw)
    feats.append(f); edges[name]=np.asarray(P,float); print(name,{k:f[k] for k in ('cx','cy','a','b','theta_deg','n_points','rms_px','arc_coverage_deg')})
    return e
# reference shape (axis ratio, orientation) for shape-constrained fits of partial arcs: the best closed sharp ellipse
e_floor,dd,tt=fit_geom(np.vstack([pts['recess_band_inner'],pts['recess_line_near']]))
e_bt,_,_=fit_geom(pts['boss_top_edge'])
# 1 silhouette
Ps=np.vstack([pts['sil_gap01'],pts['sil_gap45'],pts['sil_gap50'],pts['sil_vs_blades']])
e_sil,d,t=fit_geom(Ps); keep=np.abs(d)<1.5; e_sil,d,t=fit_geom(Ps[keep],e_sil)
add('wall_silhouette_far','Occluding outline of the hub outer body on the side away from the camera (screen upper-left half, ellipse parameter 163..345 deg): rounded top shoulder / top of the wall seen against the bench in the three gaps between blades 4-5, 5-0, 0-1 (sub-pixel fan contour, rms 0.12 px) and against the upper surfaces of blades 5, 0, 1 (traced brightness step). It is the envelope of the shoulder torus (and of the wall near the two limbs), not the image of one circle; in the 3D hub model it behaves like a circle of the outer radius ~4 units below the top face.',
    e_sil,Ps[keep],0.85,True,source='free ellipse fit')
# 2 bottom rim
Pr=np.vstack([pts['rim_right_upper'],pts['rim_right_lower'],pts['rim_bottom']])
e_rim,d,t=fit_geom(Pr,[e_sil[0]+7,e_sil[1]+20,e_sil[2]*0.97,0,0],(e_sil[3]/e_sil[2],e_sil[4]))
add('wall_bottom_rim','Lower edge of the hub outer wall on the camera side = fan silhouette against the bench: right flank v=450..491 (contour 1059..1101, above the small bump at (652.3,496.7)), right-lower v=502..569 (contour 1113..1185, down to the upper end of the cut stub) and bottom u=481..541 (contour 1352..1408, between blade 4 and the stub sliver). Between (622,571) and (544,631) the rim is hidden by the stub of removed blade 3. Arcs too short for a free fit: ellipse shape (axis ratio, orientation) fixed to that of wall_silhouette_far, centre and size free. No separate flange/lip is seen; the lowest ~15 px of the wall at the bottom (v=613..628, u=485..540) is a darker grey band (wall in shade / mould-insert patches), its upper boundary is a shading line, not a step that can be confirmed.',
    e_rim,Pr,0.45,True,source='shape-constrained fit (ratio, theta from wall_silhouette_far)',arc_segments=dict(right_upper=len(pts['rim_right_upper']),right_lower=len(pts['rim_right_lower']),bottom=len(pts['rim_bottom'])))
edges['wall_bottom_rim_right_upper']=pts['rim_right_upper']; edges['wall_bottom_rim_right_lower']=pts['rim_right_lower']; edges['wall_bottom_rim_bottom']=pts['rim_bottom']
# 3 shoulder inner (near side): onset of the shading of the rounded shoulder (soft)
G2=cv2.GaussianBlur(L,(0,0),1.2)
Psh=[]
for tdeg in np.arange(40,141,1.0):
    tr=np.deg2rad([tdeg]); P0=ell_pts(e_sil,tr)[0]; N=ell_normal(e_sil,tr)[0]
    s=np.arange(-40,-2,0.25); prof=cubic(G2,P0[0]+N[0]*s,P0[1]+N[1]*s)
    plateau=np.median(prof[(s>-38)&(s<-26)])
    below=np.where(prof<plateau-3.0)[0]
    if len(below): Psh.append(P0+N*s[below[0]])
Psh=np.array(Psh)
e_sh,d,t=fit_geom(Psh,[e_floor[0],e_floor[1],e_sil[2]*0.9,0,0],(e_floor[3]/e_floor[2],e_floor[4]))
add('shoulder_inner','SOFT: where the rounded outer shoulder starts to shade on the camera side (ellipse parameter 40..140 deg): first point, going outward from the flat annular face, where smoothed L drops 3 units below the face plateau. On the far side the top face stays uniformly bright to within ~4 px of the silhouette, so nothing can be traced there. Shape fixed to recess_floor_edge. An upper bound for the outer radius of the flat annular face on that side.',
    e_sh,Psh,0.2,False,source='shape-constrained fit (ratio, theta from recess_floor_edge)')
# 4 recess top edge (soft)
Pt=pts['recess_band_outer_soft']
e_rt,d,t=fit_geom(Pt); keep=np.abs(d)<1.5; e_rt,d,t=fit_geom(Pt[keep],e_rt)
add('recess_top_edge','Inner edge of the flat annular top face = top of the step DOWN into the central recess. Visible only as the SOFT outer boundary of the grey step band on the far side and both flanks (ellipse parameter 178..378 deg; gradient maximum of a 4-5 px wide ramp from L~91 to ~83: the top corner of the step is rounded or the step wall is strongly drafted). On the camera side the step wall collapses to a ~2 px dark line and the top edge cannot be separated from recess_floor_edge (it lies <=2 px outside it). Free fit of the 200 deg arc; expect +-1.5 px systematic uncertainty.',
    e_rt,Pt[keep],0.4,False,source='free ellipse fit')
# 5 recess floor edge (sharp, all round)
Pf=np.vstack([pts['recess_band_inner'],pts['recess_line_near']])
add('recess_floor_edge','Bottom of the step = outer edge of the recessed floor. Sharp all round: on the far side and flanks (178..378 deg) it is the crisp inner boundary of the grey step band (bright floor inside, traced as gradient maximum, rms 0.22 px); on the camera side (32..150 deg) it continues without a break as the thin (~2 px) dark line (traced as intensity minimum, rms 0.5 px; the line centre may sit up to ~0.7 px outside the true floor edge). One free ellipse fits both parts. The step band lies OUTSIDE this ellipse and is ~10 px wide at 270 deg (screen top), ~7 px at the flanks and ~2 px at 90 deg (screen bottom): the top edge is ~6 px larger in radius and displaced ~4 px up-screen, i.e. the recess goes DOWN toward the centre with a strongly drafted/rounded step wall.',
    e_floor,Pf,0.85,True,source='free ellipse fit')
edges['recess_floor_edge_far_step']=pts['recess_band_inner']; edges['recess_floor_edge_near_line']=pts['recess_line_near']
# 7 boss base
Pb=pts['boss_band_outer_all']; e_bb,d,t=fit_geom(Pb); keep=np.abs(d)<1.5; e_bb,d,t=fit_geom(Pb[keep],e_bb)
add('boss_base','Where the central boss rises UP from the recessed floor: outer boundary of the band formed by the conical boss flank. Camera side / screen bottom (10..190 deg): crisp outer edge of a uniformly dark (shaded) flank band up to 14.5 px wide; far side (190..370 deg): the flank is only 3-4 px wide and low-contrast (a thin dark line followed by a slightly brighter floor), so those points are less certain (+-1.5 px). Its centre coincides with the recess_floor_edge centre to 1 px (same plane), 5.8 px from the boss_top_edge centre.',
    e_bb,Pb[keep],0.55,True,source='free ellipse fit',near_side_only_fit=to_json(fit_geom(pts['boss_band_outer_near'])[0]))
edges['boss_base_near']=pts['boss_band_outer_near']
# 8 boss top
add('boss_top_edge','Outer edge of the flat top face of the central boss (bright top inside, flank outside), traced all round as a gradient maximum; contrast is high on the camera side and weak (0.5-1 L units/px) on the far side 230..320 deg. The boss is a truncated cone: top radius ~0.82 of the base radius. No chamfer or inner step is resolved on the boss top (radial profiles are flat from the bore to the edge).',
    e_bt,pts['boss_top_edge'],0.85,True,source='free ellipse fit')
# 9 bore
e_bore=np.load('tmp_bore.npy'); Pbore=np.load('bore_round_pts.npy'); flat=np.load('bore_flat_pts.npy')
k=np.argsort(flat[:,0]); fl=flat[k][int(0.15*len(flat)):int(0.85*len(flat))]
vx,vy,x0,y0=cv2.fitLine(fl.astype(np.float32),cv2.DIST_L2,0,0.01,0.01).ravel()
add('bore','Shaft hole in the boss top. The dark opening is NOT round: the round part (upper/left/right, 58 half-level contour points, rms 0.14 px; shape fixed to boss_top_edge) is cut by a nearly straight chord on the screen-lower side; below the chord the area inside the circle is as bright as (slightly whiter than) the boss top. Either a D-shaped bore whose flat faces screen-down, or the lit bottom/near wall of a blind hole; the chord is 4.9 px from the centre (0.43 of the radius), much deeper than the flat reported for photo 01 (0.76 R), so part of it is probably illumination. Interior is neutral dark grey (mean BGR 107,118,119), not bench brown: one cannot see through to the bench.',
    e_bore,Pbore,0.6,True,source='shape-constrained fit to the round part (ratio, theta from boss_top_edge)',shape='D-like opening (straight chord on the screen-lower side); ambiguous, see description',see_through=False,
    chord=dict(point=[round(float(x0),2),round(float(y0),2)],direction=[round(float(vx),4),round(float(vy),4)],angle_deg=round(float(np.rad2deg(np.arctan2(vy,vx))),1),distance_from_centre_px=round(float(abs((np.array([x0,y0])-e_bore[:2])@np.array([-vy,vx]))),2),points=np.round(flat,2).tolist()))
edges['bore_chord']=flat
np.savez('hub_edges.npz',**edges)
np.save('hub_feats_tmp.npy',feats,allow_pickle=True)
# straightened verification strips + overlays
cols=[(0,255,255),(0,128,255),(200,200,0),(255,255,0),(255,0,255),(0,0,255),(0,200,0),(255,128,0)]
def overlay(box,s,out,lo=60,hi=250,with_pts=True):
    u0,v0,u1,v1=box
    c=im[v0:v1,u0:u1].astype(np.float32); c=np.clip((c-lo)/(hi-lo),0,1)*255
    c=cv2.resize(c.astype(np.uint8),None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
    for i,f in enumerate(feats):
        e=[f['cx'],f['cy'],f['a'],f['b'],np.deg2rad(f['theta_deg'])]
        Q=((ell_pts(e,np.linspace(0,2*np.pi,1441))-[u0,v0]+0.5)*s).astype(np.int32)
        cv2.polylines(c,[Q.reshape(-1,1,2)],True,cols[i%len(cols)],1,cv2.LINE_AA)
        if with_pts:
            for q in ((edges[f['name']]-[u0,v0]+0.5)*s).astype(int)[::2]: cv2.circle(c,(int(q[0]),int(q[1])),1,(0,0,0),-1)
        cv2.putText(c,f['name'],(8,18+16*i),cv2.FONT_HERSHEY_SIMPLEX,0.45,cols[i%len(cols)],1,cv2.LINE_AA)
    cv2.imwrite(out,c)
overlay((345,300,685,660),4,'overlay_hub_4x.png')
overlay((345,300,685,660),4,'overlay_hub_4x_nopts.png',with_pts=False)
overlay((440,405,555,525),10,'overlay_boss_10x.png')

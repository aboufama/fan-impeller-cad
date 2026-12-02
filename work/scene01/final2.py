# scale.json (metric analysis) + best 3D hub model
import numpy as np, json
from scale_fit import *
from ell import fit_ellipse_direct
c=np.load('contour_final_tmp.npy'); N=len(c)
SEG={0:(1567,2042),1:(2062,2611),2:(2611,3205),3:(3247,313),4:(380,959),5:(1024,1510)}
def seg_idx(a,b): return np.arange(a,b+1) if b>=a else np.r_[np.arange(a,N),np.arange(0,b+1)]
mk=json.load(open('marker_lines_tmp.json'))
def backproject(K,R,t,uv,pn,p0):
    """intersect pixel rays with plane through p0 with normal pn (bench frame)"""
    d=(np.linalg.inv(K)@np.c_[uv,np.ones(len(uv))].T).T@R        # ray dirs in bench frame (R^T d)
    C=-R.T@t; s=((p0-C)@pn)/(d@pn); return C+s[:,None]*d
def analyse(r):
    q=r['q']; K,R,t=r['K'],r['R'],r['t']; g=r['g']
    ctr,ax,feats,hullpts=model(q,K,R,t,g)
    out=dict(f_px=round(float(r['f']),1),f_over_image_height=round(float(r['f']/Himg),3),hub_bottom_height_above_bench_mm=g,axis_free=bool(r['free_axis']),
        hub_outer_diameter_mm=round(2*q[3],2),wall_height_top_face_to_bottom_rim_mm=round(q[2],2),shoulder_radius_mm=round(q[4],2),
        recess_top_edge_diameter_mm=round(2*q[5],2),recess_step_depth_mm=round(q[6],2),recess_floor_edge_diameter_mm=round(2*q[7],2),
        boss_top_edge_diameter_mm=round(2*q[8],2),boss_height_above_floor_mm=round(q[9],2),boss_top_above_annular_face_mm=round(q[9]-q[6],2),boss_base_diameter_mm=round(2*q[10],2),
        axis_tilt_from_bench_normal_deg=round(float(np.degrees(np.arccos(ax[2]))),2),rms_px_all=round(r['rms_all'],3),rms_px_by_feature={k:round(v,2) for k,v in r['rms'].items()})
    cc=R@ctr+t; axc=R@ax
    out['angle_axis_to_viewing_ray_at_hub_deg']=round(float(np.degrees(np.arccos(abs(axc@cc)/np.linalg.norm(cc)))),2)
    out['camera_distance_to_hub_top_centre_mm']=round(float(np.linalg.norm(cc)),1)
    p0=project(K,R,t,ctr[None])[0]; p1=project(K,R,t,(ctr+10*ax)[None])[0]; dz=(p1-p0); out['px_per_mm_along_projected_Z_at_hub']=round(float(np.linalg.norm(dz)/10),3)
    out['projected_plusZ_screen_direction']=[round(float(x),4) for x in dz/np.linalg.norm(dz)]
    out['hub_top_centre_px']=[round(float(x),2) for x in p0]
    # bore: scale at boss top
    bt=project(K,R,t,feats['boss_top_edge']); pe=fit_ellipse_direct(bt[:,0],bt[:,1]); out['bore_round_diameter_mm']=round(2*8.73/(pe[2]/q[8]),2)
    # tip circle: max radius of each blade's contour on planes perpendicular to the axis at depth zb below the top face
    tips={}
    for zb in (5.0,13.0,21.0):
        rr=[]
        for b in range(6):
            P=backproject(K,R,t,c[seg_idx(*SEG[b])],ax,ctr-zb*ax); v=P-ctr; rad=np.linalg.norm(v-np.outer(v@ax,ax),axis=1); rr.append(float(rad.max()))
        tips[f'z_{zb:.0f}mm_below_top']=dict(tip_radius_mm_per_blade=[round(x,1) for x in rr],tip_circle_diameter_mm_mean=round(2*float(np.mean(rr)),1),tip_circle_diameter_mm_max=round(2*float(np.max(rr)),1))
    out['tip_circle']=tips
    # marker lines: consecutive mid-point distances on planes perpendicular to the axis
    mids=np.array([s['mid_points'][0] for s in mk['spacing']]+[mk['spacing'][-1]['mid_points'][1]])
    for zb in (q[2]-3.0,q[2]-12.0):
        P=backproject(K,R,t,mids,ax,ctr-zb*ax); dd=np.linalg.norm(np.diff(P,axis=0),axis=1)
        out[f'marker_mid_spacing_mm_on_plane_{q[2]-zb:.0f}mm_above_bottom_rim']=dict(each=[round(float(x),2) for x in dd],mean=round(float(dd.mean()),2))
    return out,dict(ctr=ctr,ax=ax,feats=feats,hull=r['hull'],K=K,R=R,t=t,q=q)
fo=f_orth()
grid=[]; models={}
for f in (0.7*Himg,1.0*Himg,1.4*Himg,1000.0,fo):
    for g in (0.0,5.0,10.0):
        for fa in (False,True):
            r=fit(f,g,fa); o,mdl=analyse(r); grid.append(o); models[(round(f),g,fa)]=mdl
            print(round(f),g,fa,'OD',o['hub_outer_diameter_mm'],'tipD(13mm)',o['tip_circle']['z_13mm_below_top']['tip_circle_diameter_mm_mean'],'rms',o['rms_px_all'])
np.save('scale_models.npy',{str(k):v for k,v in models.items()},allow_pickle=True)
json.dump(grid,open('scale_grid_tmp.json','w'))
rule=[]
for f in (0.7*Himg,1000.0,fo,1.0*Himg,1.4*Himg):
    K,R,t,Wd,orth=bench_pose(f); C=-R.T@t
    rule.append(dict(f_px=round(float(f),1),rule_width_mm=round(float(Wd),2),rule_width_in=round(float(Wd/25.4),4),rule_axes_non_orthogonality_deg=round(float(orth),2),
        camera_centre_bench_frame_mm=[round(float(x),1) for x in C],optical_axis_tilt_from_bench_normal_deg=round(float(np.degrees(np.arccos(-R[2,2]))),2)))
json.dump(dict(f_orthogonal_px=fo,rule=rule),open('scale_rule_tmp.json','w'))
print('f_orth',fo)

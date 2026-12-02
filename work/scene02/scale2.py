import numpy as np, json
from shapely.geometry import LineString, Point
from pose import *
from lib import jdump, resample_open, resample_closed, polylen
from strips5 import stations
import io, contextlib
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
B=np.load('tmp_bore.npy',allow_pickle=True).item()
seps=np.load('seps.npy',allow_pickle=True).item()
polys=np.load('strip_polys.npy',allow_pickle=True).item()
LB=np.load('loose_tmp.npy',allow_pickle=True).item()
BL=np.load('blades_tmp.npy',allow_pickle=True).item()
ST=np.load('strips_tmp.npy',allow_pickle=True).item()
cfan=np.load('cont_fan_final.npy')
pts=dict(C=R['pC'],D=R['pD'],E=R['pE'],F=R['pFn'])
far=np.vstack([O['far1'],O['far2']]); botp=np.vstack([O['bot'],O['rarc']])
ml,dl,_=O['line_left']; mr,dr,_=O['line_right']
keys=['12','23','34','45','56','67']
VERIFY_OUTLINE={0.7:dict(Ro=1.4380,rho=0.1359,h=0.9453),1.0:dict(Ro=1.4255,rho=0.1259,h=0.9469),1.4:dict(Ro=1.4133,rho=0.1103,h=0.9460)}   # units of recess_top_edge radius, from verify_sil_run.py
H_STRIP_MM=3.0   # assumed mean height of strip cut edges above the bench (convex-up arches)
def run(fr,h_strip_mm=H_STRIP_MM,h_loose_mm=3.0,verbose=False):
    f=fr*H
    pose,circ,rms,sol=fit_pose(f,pts)
    ex,ey,n,t=pose
    rf,zf,rmsf=fit_circle_fixed_pose(f,pose,far,1.4,-0.03)
    rb,zb,rmsb=fit_circle_fixed_pose(f,pose,botp,1.4,-1.0)
    rb2,zb2,rmsb2=fit_circle_fixed_pose(f,pose,botp,1.4,-1.0,fix_r=rf)
    rbo,zbo,rmsbo=fit_circle_fixed_pose(f,pose,B['p_up'],0.11,0.07,fix_r=None)
    # VERIFY FIX: bench plane height. The free bottom-rim circle fit (zb, 60 deg of arc incl. the blade-2 scar zone) gave a rim narrower than the
    # hub (76.8 vs 78.7 mm) and z = -27.1/-29.8/-31.0 mm for f = 0.7/1.0/1.4 H. The verifier's outline model (cylinder + rounded shoulder fitted to the
    # far arcs, left wall tangent and bottom arc; verify_sil_run.py) gives a wall height of 0.945-0.947 units for every f, in agreement with photo 01.
    V=VERIFY_OUTLINE.get(round(fr,1))
    Htop=V['h'] if V else -zb2      # hub assumed to rest on its open rim
    k=None
    for it in range(3):
        hs=0 if k is None else h_strip_mm/k
        rect={kk:backproject(seps[kk]['cut'],f,pose,-Htop+hs)[0] for kk in keys}
        pit=[]
        for a,b in zip(keys[:-1],keys[1:]):
            st=stations(rect[a],rect[b]); pit.append(np.mean([s['width_px'] for s in st]))
        pit=np.array(pit)
        pos=np.r_[0,np.cumsum(pit)]
        slope=np.polyfit(np.arange(6),pos,1)[0]
        k=10.0/slope     # mm per unit
    res=dict(f_px=f,f_over_H=fr,pose=dict(e_x=ex,e_y=ey,n=n,t_units=t),
             tilt_view_deg=float(np.rad2deg(np.arccos(-(n@(t/np.linalg.norm(t)))))),
             tilt_axis_vs_optical_axis_deg=float(np.rad2deg(np.arccos(-n[2]))),
             axis_vanishing_point_px=[float(f*n[0]/n[2]+CX0),float(f*n[1]/n[2]+CY0)],
             mm_per_unit=float(k),unit='radius of recess_top_edge circle',
             pitch_units=pit,pitch_mm=pit*k,pitch_regression_mm=10.0,pitch_sd_mm=float(np.std(pit*k,ddof=1)),
             circles_units=dict(recess_top_edge=circ['C'],recess_floor_edge=circ['D'],boss_base=circ['E'],boss_top_edge=circ['F'],
                                wall_silhouette_far=(rf,zf),wall_bottom_rim_free=(rb,zb),wall_bottom_rim_r_fixed=(rb2,zb2),bore_upper_arc=(rbo,zbo)),
             rms_px=dict(rms,far=rmsf,bottom_free=rmsb,bottom_rfixed=rmsb2,bore=rmsbo),Htop_units=float(Htop))
    # local image scale at strips and at hub
    c0=np.array([[215.0,900.0]]); 
    def loc_scale(p,z):
        a=backproject(np.array([p,p+[1,0],p+[0,1]]),f,pose,z)[0]
        return 1/(np.hypot(*(a[1]-a[0]))*k), 1/(np.hypot(*(a[2]-a[0]))*k)
    res['px_per_mm_at_strips_bench_plane_u_v']=loc_scale(np.array([215.0,900.0]),-Htop)
    res['px_per_mm_at_loose_blade_bench_plane_u_v']=loc_scale(np.array([437.0,900.0]),-Htop)
    res['px_per_mm_at_hub_top_plane_u_v']=loc_scale(np.array([395.0,356.0]),0.0)
    d={}
    d['hub_outer_diameter_mm']=2*(V['Ro'] if V else rf)*k      # VERIFY FIX: cylinder wall diameter from the outline model (was: far-silhouette circle, which lies on the shoulder roundover)
    d['far_silhouette_circle_diameter_mm']=2*rf*k
    d['shoulder_roundover_radius_mm_outline_model']=(V['rho']*k) if V else None
    d['hub_wall_height_top_face_to_bottom_rim_mm_outline_model']=(V['h']*k) if V else None
    d['recess_top_edge_diameter_mm']=2*k
    d['recess_floor_edge_diameter_mm']=2*circ['D'][0]*k
    d['boss_base_diameter_mm']=2*circ['E'][0]*k
    d['boss_top_edge_diameter_mm']=2*circ['F'][0]*k
    d['bore_diameter_mm']=2*rbo*k
    d['recess_floor_depth_below_top_face_mm']=-circ['D'][1]*k
    d['boss_base_z_mm']=circ['E'][1]*k
    d['boss_top_z_mm']=circ['F'][1]*k
    d['bore_upper_arc_z_mm']=zbo*k
    d['far_silhouette_circle_z_mm']=zf*k
    d['shoulder_roundover_radius_mm_if_circular']=-zf*k/(1-np.sin(np.deg2rad(res['tilt_view_deg'])))
    d['hub_wall_bottom_rim_z_mm_free_fit']=zb*k
    d['hub_wall_bottom_rim_diameter_mm_free_fit']=2*rb*k
    d['hub_wall_bottom_rim_z_mm_r_fixed_to_far']=zb2*k
    # dimples and flat
    dm=np.array([[369.8,304.1],[463.3,361.1],[352.9,409.6]])
    xy=backproject(dm,f,pose,circ['D'][1])[0]*k
    d['dimples_xy_mm_fan_frame']=xy; d['dimples_radius_mm']=np.hypot(xy[:,0],xy[:,1]); d['dimples_azimuth_deg']=np.rad2deg(np.arctan2(xy[:,1],xy[:,0]))
    fl=np.array([[387.0,356.2],[401.1,354.1]]); fxy=backproject(fl,f,pose,circ['F'][1])[0]*k
    mid=fxy.mean(0); dv=fxy[1]-fxy[0]; dv/=np.hypot(*dv)
    d['bore_flat_distance_from_axis_mm_at_boss_top_plane']=float(abs(mid[0]*(-dv[1])+mid[1]*dv[0]))
    d['bore_flat_chord_length_mm']=float(np.hypot(*(fxy[1]-fxy[0])))
    # blade tips
    tips={}
    for b in BL['blades']:
        if b.get('removed'): continue
        p=np.array([[b['tip_point']['u'],b['tip_point']['v']]])
        rr={}
        for nm,z in (('z=0 (hub top plane)',0.0),('z=mid wall',-Htop/2),('z=bench',-Htop)):
            # farthest contour point from axis in this plane, over the blade's contour segment
            i,j=b['contour_index_range']; seg=cfan[i:j+1] if i<=j else np.vstack([cfan[i:],cfan[:j+1]])
            q=backproject(seg,f,pose,z)[0]*k; rad=np.hypot(q[:,0],q[:,1])
            rr[nm]=float(rad.max())
        tips[str(b['index'])]=rr
    d['blade_tip_radius_mm_by_assumed_tip_height']=tips
    vals=[tips[b]['z=mid wall'] for b in ('0','4','5')]
    d['fan_tip_circle_diameter_mm_mid_wall_height_blades_0_4_5']=dict(mean=2*float(np.mean(vals)),per_blade=[2*v for v in vals])
    res['dims']=d
    # loose blade
    hl=h_loose_mm/k
    c=LB['c']; q=backproject(c,f,pose,-Htop+hl)[0]*k
    r_i,l_i,t_i=LB['right'],LB['left'],LB['tip_i']
    midr=0.5*(q[r_i]+q[l_i]); dd=np.hypot(*(q-midr).T); ti=int(np.argmax(dd))
    ax=q[ti]-midr; Lax=np.hypot(*ax); ax/=Lax; pr=np.array([-ax[1],ax[0]])
    s=(q-midr)@ax; w=(q-midr)@pr
    lb=dict(root_chord_mm=float(np.hypot(*(q[r_i]-q[l_i]))),length_rootchord_mid_to_tip_mm=float(Lax),max_width_mm=float(w.max()-w.min()))
    # root edge sag
    root=q[r_i:l_i+1]; ch=q[l_i]-q[r_i]; chn=np.array([-ch[1],ch[0]])/np.hypot(*ch)
    sg=(root-q[r_i])@chn; 
    if (q[ti]-q[r_i])@chn<0: sg=-sg
    lb['root_edge_max_rise_toward_tip_mm']=float(sg.max())
    lb['length_root_edge_deepest_point_to_tip_mm']=float(Lax-sg.max())
    # width at stations from tip (10 mm steps along axis)
    ws=[]
    for dist in np.arange(10,Lax,10):
        sv=Lax-dist
        # intersect contour with line s=sv
        cr=[]
        for a in range(len(q)):
            b=(a+1)%len(q)
            if (s[a]-sv)*(s[b]-sv)<=0 and s[a]!=s[b]:
                tt=(sv-s[a])/(s[b]-s[a]); cr.append(w[a]+tt*(w[b]-w[a]))
        if len(cr)>=2: ws.append(dict(distance_from_tip_mm=float(dist),width_mm=float(max(cr)-min(cr))))
    lb['width_at_stations_from_tip']=ws
    res['loose_blade']=lb; res['loose_outline_mm']=q; res['loose_idx']=(r_i,l_i,ti)
    # strips
    sd={}; so={}
    hs=h_strip_mm/k
    for kk in range(1,8):
        e=ST['strips'][kk-1]; ent={}
        poly=np.asarray(e['contour']); qp=backproject(poly,f,pose,-Htop+hs)[0]*k; so[kk]=qp
        for side in ('edge_tip_side','edge_root_side'):
            if e[side] is None: continue
            cl=np.asarray(e[side]['centreline']); qc=backproject(cl,f,pose,-Htop+hs)[0]*k
            ent[side+'_planview_length_mm']=float(polylen(qc)); ent[side+'_end_to_end_chord_mm']=float(np.hypot(*(qc[-1]-qc[0])))
            so[f'{kk}_{side}']=qc
        if e['edge_tip_side'] and e['edge_root_side']:
            A=so[f'{kk}_edge_tip_side']; Bq=so[f'{kk}_edge_root_side']
            st=stations(A,Bq); ent['width_stations_mm']=[s_['width_px'] for s_ in st]; ent['width_mean_mm']=float(np.mean(ent['width_stations_mm']))
        if kk==1:
            L12=LineString(so['1_edge_root_side']); ent['cap_height_mm']=float(max(L12.distance(Point(p)) for p in qp))
        m=qp.mean(0); u_,s_,vt=np.linalg.svd(qp-m); tt=(qp-m)@vt[0]; ent['extent_along_axis_mm']=float(tt.max()-tt.min())
        sd[str(kk)]=ent
    res['strips']=sd; res['strips_outline_mm']=so
    # total span tip->root of strips (sum) for cross-check with loose blade
    res['strips_sum_tip_to_root_mm']=float(sd['1']['cap_height_mm']+sum(pit*k)+sd['7']['width_mean_mm'])
    return res
if __name__=='__main__':
    out={}
    for fr in (0.7,1.0,1.4):
        r=run(fr); out[fr]=r
        d=r['dims']
        print(f"f={fr}H mm/unit={r['mm_per_unit']:.3f} pitch_mm={np.round(r['pitch_mm'],2)} sd={r['pitch_sd_mm']:.2f} px/mm strips={np.round(r['px_per_mm_at_strips_bench_plane_u_v'],3)} hub={np.round(r['px_per_mm_at_hub_top_plane_u_v'],3)}")
        print('   hubOD %.2f recessTop %.2f floor %.2f bossBase %.2f bossTop %.2f bore %.2f | depth %.2f bossBaseZ %.2f bossTopZ %.2f farZ %.2f shoulderR %.2f rimZ %.2f/%.2f rimD %.2f'%(d['hub_outer_diameter_mm'],d['recess_top_edge_diameter_mm'],d['recess_floor_edge_diameter_mm'],d['boss_base_diameter_mm'],d['boss_top_edge_diameter_mm'],d['bore_diameter_mm'],d['recess_floor_depth_below_top_face_mm'],d['boss_base_z_mm'],d['boss_top_z_mm'],d['far_silhouette_circle_z_mm'],d['shoulder_roundover_radius_mm_if_circular'],d['hub_wall_bottom_rim_z_mm_free_fit'],d['hub_wall_bottom_rim_z_mm_r_fixed_to_far'],d['hub_wall_bottom_rim_diameter_mm_free_fit']))
        print('   tips',{b:{kk.split(' ')[0]:round(v,1) for kk,v in vv.items()} for b,vv in d['blade_tip_radius_mm_by_assumed_tip_height'].items()})
        print('   tipD',d['fan_tip_circle_diameter_mm_mid_wall_height_blades_0_4_5'])
        print('   dimples r',np.round(d['dimples_radius_mm'],2),'az',np.round(d['dimples_azimuth_deg'],1),'flat dist %.2f chord %.2f'%(d['bore_flat_distance_from_axis_mm_at_boss_top_plane'],d['bore_flat_chord_length_mm']))
        lb=r['loose_blade']; print('   loose: chord %.2f len %.2f maxw %.2f rise %.2f'%(lb['root_chord_mm'],lb['length_rootchord_mid_to_tip_mm'],lb['max_width_mm'],lb['root_edge_max_rise_toward_tip_mm']),[round(w['width_mm'],1) for w in lb['width_at_stations_from_tip']])
        print('   strips sum %.2f'%r['strips_sum_tip_to_root_mm'],{kk:(round(v.get('width_mean_mm',v.get('cap_height_mm',0)),2),round(v.get('edge_root_side_end_to_end_chord_mm',0),1)) for kk,v in r['strips'].items()})
    np.save('scale_tmp.npy',out,allow_pickle=True)

import numpy as np, cv2, json
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from lib import *
from ell import *
import fit3d
from fit3d import rot, project, circles, NAMES, H_img, PP, R_FLOOR, circle_ellipse
from scale import backproject, analyse, local_scale
from azim import azimuth_of
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy'); n=len(C)
R2=lambda a:[round(float(x),2) for x in np.ravel(a)]
feats=list(np.load('hub_feats_tmp.npy',allow_pickle=True))
F={f['name']:f for f in feats}
res=np.load('fit3d_results.npy',allow_pickle=True).item()
hub_c=np.array([F['recess_floor_edge']['cx'],F['recess_floor_edge']['cy']])
BASE=(1.0,True); G_UNITS=3.0
base=analyse(*BASE,G_UNITS); U=base['unit_mm']; Rm,tm,fm=base['R'],base['t'],base['f_px']; dm=base['d']
def az_of(pt,z,Rr): return round(azimuth_of(np.array(pt,float),z,Rr,Rm,tm,fm)[0],1)
# ====================== blades.json
ridges=np.load('ridges_tmp.npy',allow_pickle=True).item()
def seg_idx(i0,i1): return np.arange(i0,i1+1) if i1>=i0 else np.r_[np.arange(i0,n),np.arange(0,i1+1)]
B={0:dict(ccw=2720,cw=225),1:dict(ccw=301,cw=977),4:dict(ccw=1411,cw=2023),5:dict(ccw=2093,cw=2660)}
rk={0:(395,257),1:(700,307),5:(245,475),4:(377,697)}
blades=[]
notes={
 0:dict(higher_edge='undetermined in this photo (both edges emerge from behind the far hub silhouette; no detached shadow visible). By analogy with blades 4/5 the counter-clockwise (screen-left) edge is the raised one.',higher_edge_confidence=0.3,
        root='hidden: the blade passes behind the far-side hub silhouette; the two junctions are where its edges cross the hub outline, not root end points',root_upper=None,root_lower=None),
 1:dict(higher_edge='counter-clockwise edge (screen upper-left, from junction (571.0,340.8) to the tip) is the raised one; the clockwise edge (screen lower-right) lies on/near the bench: only a thin contact shadow runs along it.',higher_edge_confidence=0.6,
        root='root-side (hub-facing) edge of the blade is visible as a STRAIGHT edge from the wedge apex (620.5,374.9) to the corner (665.5,438.3) (contour 977 back to 896); between it and the hub shoulder lies a wedge-shaped gap 0..12 px wide, grey (shaded wall / kerf) in its upper part and bench-brown below v~408. The clockwise root corner sits 17-21 px OUTSIDE the hub outline. Interpreted as a saw kerf (made while blade 2 was removed) that has freed the clockwise ~1/3 of the root; see stub.json.',
        root_upper=None,root_lower=dict(u=665.5,v=438.3,note='clockwise (low) corner of the blade, detached from the wall; ragged'),root_visible_edge=[[620.5,374.9],[665.5,438.3]]),
 4:dict(higher_edge='counter-clockwise edge (screen right, running from (479.9,628.2) to the tip) is the raised one: it crosses in front of the lower part of the hub wall (boundary u~478..480, v 612..628) and throws a 25-30 px wide detached shadow on the bench to its right; the clockwise edge (screen upper-left) emerges from behind the hub at (410.9,590.7).',higher_edge_confidence=0.75,
        root='counter-clockwise root end is high on the wall: the blade edge meets the wall near the top-of-wall line at about (478,612) (+-3 px) and the hub/blade crease then follows the shoulder line to the cw junction (410.9,590.7), where the root disappears behind the hub; the low (clockwise) root end is hidden.',
        root_upper=dict(u=478.0,v=612.0,uncertainty_px=3.0),root_lower=None),
 5:dict(higher_edge='counter-clockwise edge (screen lower edge, from (368.6,536.6) to the tip) is the raised one: a ~20 px wide shadow band lies below it on the bench; the clockwise (upper) edge emerges from behind the hub.',higher_edge_confidence=0.6,
        root='hidden behind the far-side hub silhouette (junctions are edge/outline crossings)',root_upper=None,root_lower=None)}
for b in range(6):
    if b in (2,3):
        blades.append(dict(index=b,removed=True,note=('blade 2 = the MARKED blade (cut into the 7 numbered strips): the hub-top handwriting sits next to its counter-clockwise root end, as in photo 01; sawn off nearly flush, see stub.json' if b==2 else 'blade 3 = the whole loose blade lying bottom-right; a tapered stub band + sliver remains on the hub, see stub.json'),
                           nominal_tip_screen_angle_deg=[ -37.2+60*1.0+7, 127.2-55][b-2] if False else None,
                           expected_root_azimuth_fan_deg=dict(ccw_edge=[18.0,323.0][b-2],note='fan-frame azimuth (ccw on screen, 0 = +u) of the blade ccw edge at the hub, from the 60 deg pattern (blade 4: 258, blade 3 stub end: 323, blade 1 cw corner: 19)')))
        continue
    i0,i1=B[b]['ccw'],B[b]['cw']; idx=seg_idx(i0,i1) if b!=1 else seg_idx(301,977)
    P=C[idx]; r=np.hypot(*(P-hub_c).T)
    if b==1: r[idx>896]=0
    k=int(np.argmax(r)); tip=P[k]
    hl=[dict(kind='automatic bright-ridge detection (Hessian, sigma 2.5 px); mostly rim/edge highlights, see description',polyline=np.round(Pp[::3],1).tolist(),length_px=round(float(np.hypot(*np.diff(Pp,axis=0).T).sum()),1)) for Pp in ridges.get(rk[b],[])]
    d=dict(index=b,removed=False,
           tip=dict(u=round(float(tip[0]),2),v=round(float(tip[1]),2),contour_index=int(idx[k]),r_px_from_hub_centre=round(float(r[k]),2),screen_angle_deg=round(float(np.rad2deg(np.arctan2(tip[1]-hub_c[1],tip[0]-hub_c[0]))),2),
                    note='contour point farthest from the hub centre (recess_floor_edge ellipse centre); blunt maximum: +-10 contour points move r by <0.3 px'),
           junctions=dict(ccw_side=dict(u=round(float(C[i0][0]),2),v=round(float(C[i0][1]),2),contour_index=int(i0),azimuth_fan_deg=az_of(C[i0],dm['z_sil'],dm['R_out'])),
                          cw_side=dict(u=round(float(C[i1][0]),2),v=round(float(C[i1][1]),2),contour_index=int(i1),azimuth_fan_deg=az_of(C[i1],dm['z_sil'],dm['R_out']))),
           contour_index_range=[int(i0),int(i1)],contour_wraps=bool(i1<i0),n_contour_points=int(len(idx)),
           highlight_lines=hl,higher_edge=notes[b]['higher_edge'],higher_edge_confidence=notes[b]['higher_edge_confidence'],
           root_attachment=dict(description=notes[b]['root'],upper_end=notes[b]['root_upper'],lower_end=notes[b]['root_lower']))
    if b==1:
        d['junctions']['cw_side']['note']='apex of the wedge-shaped gap between hub and blade (not an intact junction)'
        d['junctions']['cw_corner_of_blade']=dict(u=665.5,v=438.3,contour_index=896,note='clockwise root corner of the blade (ragged, detached)')
        d['contour_index_range_moulded_edges']=[301,850]; d['contour_index_range_ragged_edge']=[850,896]; d['contour_index_range_root_side_cut_edge']=[896,977]
        d['root_attachment']['visible_root_side_edge']=notes[1]['root_visible_edge']
        d['damage']='clockwise root corner region sawn/ragged: lower edge ragged with dark specks from (665.5,438.3) to about (702,414) (contour 850..896); root-side edge straight (896..977) with a gap to the hub. Treat contour 850..977 and the blade surface within ~15 px of it as unreliable.'
    blades.append(d)
    print('blade',b,d['tip'],d['junctions']['ccw_side'],d['junctions']['cw_side'])
gaps=dict(between_0_and_1=[226,300],between_4_and_5=[2024,2092],between_5_and_0=[2661,2719],
          near_side_wall_and_stubs=[978,1410],note='contour index ranges where the hub (or the stubs) forms the silhouette; 978..1058 = hub shoulder side of the wedge gap, 1059..1185 right flank of the wall (bottom rim), 1186..1346 stub of blade 3 with sliver, 1347..1410 bottom rim')
json.dump(dict(photo='05',hub_centre_used=R2(hub_c),indexing='0..5 clockwise on screen from the blade whose tip is nearest the image top (blade 0 at ~11:30); contour_fan.json runs clockwise on screen, so each blade segment starts at its ccw-side junction and ends at its cw-side junction',
               removed=[2,3],blades=blades,gaps=gaps,
               notes='Junctions of blades 0, 4(cw), 5 are crossings of a blade edge with the hub outline (the root itself is hidden behind the far side of the hub). Highlight lines were found automatically; only blade 5 shows clear interior specular streaks (two parallel ~40 px streaks around (265,462)), the other entries are bright rims along blade edges. Azimuths are in the fan frame of the baseline 3D hub fit (f = 1.0 x image height), counter-clockwise on screen, 0 deg = +u.'),open('blades.json','w'),indent=1)
# ====================== loose blade
Lc=np.load('cont_loose_ref.npy'); nl=len(Lc)
ml=np.zeros((H,W),np.uint8); big=np.zeros((H*4,W*4),np.uint8); cv2.fillPoly(big,[np.round((Lc+0.5)*4-0.5).astype(np.int32).reshape(-1,1,2)],255); ml[cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)>=128]=255
cv2.imwrite('mask_loose_blade.png',ml)
k=5; a=Lc-np.roll(Lc,k,0); b_=np.roll(Lc,-k,0)-Lc
ang=np.rad2deg(np.arctan2(a[:,0]*b_[:,1]-a[:,1]*b_[:,0],(a*b_).sum(1)))
low=np.where(Lc[:,1]>1150)[0]
left=low[Lc[low,0]<560]; right=low[Lc[low,0]>640]
iBL=int(left[np.argmax(ang[left])]); iBR=int(right[np.argmax(ang[right])])
root_idx=seg_idx(iBR,iBL) if True else None
def seg2(i0,i1): return np.arange(i0,i1+1) if i1>=i0 else np.r_[np.arange(i0,nl),np.arange(0,i1+1)]
ri=seg2(iBR,iBL); rootP=Lc[ri]
mid=0.5*(Lc[iBL]+Lc[iBR]); rr=np.hypot(*(Lc-mid).T); iT=int(np.argmax(rr)); tipL=Lc[iT]
print('loose: BL',Lc[iBL].round(1),iBL,'BR',Lc[iBR].round(1),iBR,'tip',tipL.round(1),iT,'root pts',len(ri))
# sag of the root edge relative to the chord
ch=Lc[iBL]-Lc[iBR]; chn=ch/np.linalg.norm(ch); nrm=np.array([-chn[1],chn[0]]); sag=(rootP-Lc[iBR])@nrm
loose_hl=[np.round(P[::2],1).tolist() for P in ridges.get('loose',[])]
loose=dict(photo='05',contour=np.round(Lc,2).tolist(),contour_orientation='clockwise on screen',n_points=nl,
  tip=dict(u=round(float(tipL[0]),2),v=round(float(tipL[1]),2),contour_index=iT,note='contour point farthest from the midpoint of the root chord'),
  root_corners=dict(screen_left=dict(u=round(float(Lc[iBL][0]),2),v=round(float(Lc[iBL][1]),2),contour_index=iBL),screen_right=dict(u=round(float(Lc[iBR][0]),2),v=round(float(Lc[iBR][1]),2),contour_index=iBR)),
  root_sawn_edge=dict(contour_index_range=[iBR,iBL],n_points=int(len(ri)),chord_px=round(float(np.linalg.norm(ch)),2),polyline_length_px=round(float(np.hypot(*np.diff(rootP,axis=0).T).sum()),2),
                      max_sag_px=round(float(np.abs(sag).max()),2),sag_direction='toward the tip (edge is concave: an arc bulging into the blade, as expected for a cut that followed the round hub wall)',
                      note='rough/ragged sawn edge with burrs (+-1.5 px); everything else on the contour is the smooth moulded outline'),
  moulded_edges=dict(contour_index_range=[iBL,iBR],note='from the screen-left root corner clockwise over the tip to the screen-right root corner'),
  bbox=[R2(Lc.min(0)),R2(Lc.max(0))],
  highlight_lines=dict(polylines=loose_hl,description='one bright specular streak in the upper-left quarter, running from about (512,975) through (530,1010) toward (548,1060) (auto-detected ridge covers its brightest 25 px); a second broad bright patch near the tip at (545..570, 950..990); no sharp crease',confidence=0.4),
  face_up=dict(belief='BACK (-Z, the face that was toward the open underside of the hub) is up',confidence=0.6,
     reasoning=['Outline chirality: with tip up / root down the loose blade has its long slanted side edge on the screen LEFT (u 470 at v=1040 -> 522 at the root) and a nearly vertical side edge on the right (694 -> 668), whereas the reassembled numbered strips (same tip-up layout) have the slanted side on the RIGHT (459 -> 405) and the vertical side on the left (~240..258). The two detached blades are therefore lying with opposite faces up.',
                'The strips carry the marker lines/ink and the hand-written numbers, i.e. they show the face that was drawn on in photo 01 = the +Z (closed-hub side) face. Hence the loose blade shows its -Z face.',
                'Caveat: this rests on the strips being laid marked-face up and on both blades having the same outline; it should be confirmed by mirroring loose_blade_outline_mm.json against the fitted blade planform.'],
     concave_or_convex_up='undetermined from this photo (weak hint: a darker band along the right edge and no shadow at the tip, i.e. side edges lifted, which would mean the concave side is up; confidence 0.3)'))
json.dump(loose,open('loose_blade.json','w'),indent=1)
np.save('loose_idx.npy',np.array([iBL,iBR,iT]))

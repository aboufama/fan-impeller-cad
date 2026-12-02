# contour_fan.json, mask_ignore.png, blades.json
import cv2, numpy as np, json
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png'); H,W=im.shape[:2]
f=np.load('f.npy'); fs=cv2.GaussianBlur(f,(0,0),0.6)
c=np.load('contour_final_tmp.npy'); N=len(c)
json.dump([[round(float(u),2),round(float(v),2)] for u,v in c],open('contour_fan.json','w'))
ctr=np.array([481.02,588.89])     # recess_top_edge ellipse centre (hub top-face centre)
# normals (outward)
cs=ndi.gaussian_filter1d(c,2.0,axis=0,mode='wrap'); t=np.roll(cs,-1,axis=0)-np.roll(cs,1,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)
n=np.c_[t[:,1],-t[:,0]]
m=cv2.imread('mask_fan.png',0)>0
tst=c+3*n; ins=ndi.map_coordinates(m.astype(np.float32),[tst[:,1],tst[:,0]],order=1)
if ins.mean()>0.5: n=-n
samp=lambda P: ndi.map_coordinates(fs,[P[:,1],P[:,0]],order=1)
fin=np.mean([samp(c-d*n) for d in (2.0,3.0,4.0)],axis=0); fout=np.mean([samp(c+d*n) for d in (2.0,3.0,4.0)],axis=0)
contrast=fin-fout
low=contrast<40
print('low-contrast contour points:',int(low.sum()),'of',N)
lab,k=ndi.label(low)
for i in range(1,k+1):
    idx=np.nonzero(lab==i)[0]; print('  run',idx[0],idx[-1],'centre',c[idx].mean(0).round(1),'min contrast',contrast[idx].min().round(0))
corners={ 'b3_cw':313,'kink_G34':345,'b4_ccw':380,'b4_cw':959,'b5_ccw':1024,'b5_cw':1510,'b0_ccw':1567,'b0_cw':2042,'b1_ccw':2062,'b12':2611,'b2_cw':3205,'b3_ccw':3247}
ign=np.zeros((H,W),np.uint8)
for i in np.nonzero(low)[0]: cv2.circle(ign,(int(round(c[i,0])),int(round(c[i,1]))),3,255,-1)
for nm,i in corners.items():
    if nm=='kink_G34': continue
    cv2.circle(ign,(int(round(c[i,0])),int(round(c[i,1]))),4,255,-1)
for p in np.load('ink_runs.npy'): cv2.circle(ign,(int(round(p[0])),int(round(p[1]))),4,255,-1)
cv2.imwrite('mask_ignore.png',ign); print('mask_ignore px',int((ign>0).sum()))
# ---------------- blades
SEG={0:(1567,2042),1:(2062,2611),2:(2611,3205),3:(3247,313),4:(380,959),5:(1024,1510)}
def seg_idx(a,b): return np.arange(a,b+1) if b>=a else np.r_[np.arange(a,N),np.arange(0,b+1)]
hl=json.load(open('highlights_tmp.json'))
mk=json.load(open('marker_lines_tmp.json'))
root={2:dict(upper=[616.0,625.0],lower=[573.5,716.2],confidence=0.4,note='root line visible on the right/near-right wall; upper end where the high (ccw) edge meets the wall limb, lower end = contour corner at the bottom rim'),
      3:dict(upper=[532.5,721.0],lower=[445.1,742.7],confidence=0.45,note='blade points at the camera; root line runs along the foot of the near wall, rising to the right; lower end hidden in an ink/shadow crevice'),
      4:dict(upper=[396.0,704.0],lower=[356.3,651.8],confidence=0.4,note='root line faintly visible on the left/near-left wall as a curved fillet line between these points')}
ev={2:'direct: its ccw edge shows a bright edge face (thickness) and passes in front of the hub wall up to the limb; cw edge meets the wall bottom rim',
    3:'direct: right (ccw) edge climbs ~14 px up the wall above the bottom rim and shows its edge face; left (cw) edge meets the bottom rim',
    4:'direct: lower-on-screen (ccw) edge shows its edge face and occludes the lower-left wall; upper-on-screen (cw) edge meets the bottom rim on the left limb',
    0:'inferred from 6-fold symmetry; left (ccw) edge shows a bright edge band',1:'inferred from 6-fold symmetry',5:'inferred from 6-fold symmetry'}
blades=[]
for b in range(6):
    a,e=SEG[b]; idx=seg_idx(a,e); P=c[idx]; r=np.hypot(*(P-ctr).T); j=int(np.argmax(r))
    d=dict(index=b,tip=dict(u=round(float(P[j,0]),2),v=round(float(P[j,1]),2),contour_index=int(idx[j]),r_px_from_hub_centre=round(float(r[j]),2),
             screen_angle_deg=round(float(np.degrees(np.arctan2(P[j,1]-ctr[1],P[j,0]-ctr[0]))),2)),
           junctions=dict(ccw_side=dict(u=round(float(c[a,0]),2),v=round(float(c[a,1]),2),contour_index=int(a),faces_blade=(b-1)%6),
                          cw_side=dict(u=round(float(c[e,0]),2),v=round(float(c[e,1]),2),contour_index=int(e),faces_blade=(b+1)%6),uncertainty_px=2.0),
           contour_index_range=[int(a),int(e)],contour_wraps=bool(e<a),n_contour_points=int(len(idx)),
           higher_edge=dict(edge='ccw_side (the edge facing blade index-1; the start of this blade\'s contour segment)',evidence=ev[b],confidence=0.85 if b in (2,3,4) else 0.6),
           highlight_line=None if hl.get(str(b)) is None else dict(polyline=hl[str(b)]['polyline'],kind='bright ridge of the luminance (specular highlight along the blade camber); largest ridge component only; NOT a verified geometric crease',confidence=0.3),
           root_attachment=root.get(b,None))
    if b in (0,1,5): d['root_attachment_note']='far-side blade: the root line lies on the far wall hidden behind the hub top; only the junctions with the hub silhouette are visible'
    blades.append(d)
    print(b,'tip',d['tip'],'ccw',d['junctions']['ccw_side']['u'],d['junctions']['ccw_side']['v'],'cw',d['junctions']['cw_side']['u'],d['junctions']['cw_side']['v'])
# marked blade
lines=mk['lines']
for Ld in lines:
    mu=(Ld['left_edge_point'][0]+Ld['right_edge_point'][0])/2; mv=float(np.polyval(Ld['cubic_v_of_u'],mu))
    Ld['mid_point']=[round(mu,2),round(mv,2)]; Ld['mid_r_px_from_hub_centre']=round(float(np.hypot(mu-ctr[0],mv-ctr[1])),2)
    Ld['end_point_uncertainty_px']=dict(left=1.5,right=3.0)
blades[3]['marker_lines']=dict(n_lines=6,order='hub outward (1 = nearest the hub)',lines=lines,spacing_px=mk['spacing'],
    note='centre_line = ink-darkness-weighted centroid per column (every 2nd column); left/right_edge_point = cubic extrapolated to the fan contour; the ink stops 2-13 px short of the right (high) edge and the right edge face carries ink smears. Left edge = cw side (low edge), right edge = ccw side (high edge). Line 4 and 5 were drawn twice (thicker over the right half). Spacing varies 28-37 px (hand drawn).',
    mean_mid_spacing_px=round(float(np.mean([s['mid_to_mid_px'] for s in mk['spacing']])),2))
out=dict(photo='01',hub_centre_used=[481.02,588.89],indexing='0..5 clockwise on screen from the blade whose tip is nearest the image top; contour_fan.json runs clockwise on screen, so each blade segment starts at its ccw-side junction and ends at its cw-side junction',
         gaps=dict(note='contour index ranges where the hub outline itself is the fan silhouette, between blades',
                   between_3_and_4=[313,380],between_4_and_5=[959,1024],between_5_and_0=[1510,1567],between_0_and_1=[2042,2062],between_1_and_2=[2611,2611],between_2_and_3=[3205,3247]),
         marked_blade_index=3,blades=blades)
json.dump(out,open('blades.json','w'),indent=1)

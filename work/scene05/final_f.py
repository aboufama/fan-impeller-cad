import numpy as np, cv2, json, os, shutil
from lib import *
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy')
bl=json.load(open('blades.json')); lo=json.load(open('loose_blade.json')); st=json.load(open('stub.json'))
# blades overlay 2x
u0,v0,u1,v1=110,120,850,840; s=2
c=cv2.resize(im[v0:v1,u0:u1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
tr=lambda P:((np.asarray(P,float)-[u0,v0]+0.5)*s).astype(np.int32)
cv2.polylines(c,[tr(C).reshape(-1,1,2)],True,(0,0,255),1,cv2.LINE_AA)
for b in bl['blades']:
    if b['removed']: continue
    t=tr([b['tip']['u'],b['tip']['v']]); cv2.drawMarker(c,(int(t[0]),int(t[1])),(255,0,0),cv2.MARKER_CROSS,16,2); cv2.putText(c,f"tip {b['index']}",(int(t[0])+8,int(t[1])-8),cv2.FONT_HERSHEY_SIMPLEX,0.6,(255,0,0),2)
    for k,j in b['junctions'].items():
        q=tr([j['u'],j['v']]); cv2.circle(c,(int(q[0]),int(q[1])),6,(0,160,0),2); cv2.putText(c,f"{b['index']}{k[:3]}",(int(q[0])+8,int(q[1])+4),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,120,0),1)
    for h in b['highlight_lines']:
        cv2.polylines(c,[tr(h['polyline']).reshape(-1,1,2)],False,(0,200,255),1,cv2.LINE_AA)
    ra=b['root_attachment']
    for e in ('upper_end','lower_end'):
        if ra.get(e): q=tr([ra[e]['u'],ra[e]['v']]); cv2.drawMarker(c,(int(q[0]),int(q[1])),(255,0,255),cv2.MARKER_TILTED_CROSS,12,2)
for sb in st['stubs']:
    for e in ('upper_end_on_wall','lower_end_on_wall'):
        q=tr([sb[e]['u'],sb[e]['v']]); cv2.drawMarker(c,(int(q[0]),int(q[1])),(0,128,255),cv2.MARKER_DIAMOND,12,2)
hc=tr(bl['hub_centre_used']); cv2.drawMarker(c,(int(hc[0]),int(hc[1])),(0,0,255),cv2.MARKER_CROSS,14,1)
cv2.imwrite('overlay_blades_2x.png',c)
# loose blade overlay 4x
u0,v0,u1,v1=455,925,715,1215; s=4
c=cv2.resize(im[v0:v1,u0:u1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC)
P=np.array(lo['contour']); i0,i1=lo['root_sawn_edge']['contour_index_range']
cv2.polylines(c,[tr(P).reshape(-1,1,2)],True,(0,0,255),1,cv2.LINE_AA)
idx=np.arange(i0,i1+1) if i1>=i0 else np.r_[np.arange(i0,len(P)),np.arange(0,i1+1)]
cv2.polylines(c,[tr(P[idx]).reshape(-1,1,2)],False,(0,200,255),2,cv2.LINE_AA)
for nm,pt,col in (('tip',lo['tip'],(255,0,0)),('root L',lo['root_corners']['screen_left'],(0,160,0)),('root R',lo['root_corners']['screen_right'],(0,160,0))):
    q=tr([pt['u'],pt['v']]); cv2.drawMarker(c,(int(q[0]),int(q[1])),col,cv2.MARKER_CROSS,20,2); cv2.putText(c,nm,(int(q[0])+10,int(q[1])-10),cv2.FONT_HERSHEY_SIMPLEX,0.7,col,2)
for h in lo['highlight_lines']['polylines']: cv2.polylines(c,[tr(h).reshape(-1,1,2)],False,(255,0,255),1,cv2.LINE_AA)
cv2.imwrite('overlay_loose_blade_4x.png',c)
# stub overlay (8x) already drawn as z_stub.png -> copy; 3D model overlay copy
shutil.copy('z_stub.png','overlay_stub_8x.png'); shutil.copy('h_fit3d_f10.png','overlay_hub_model_f1p0_4x.png'); shutil.copy('z_wedge.png','overlay_blade1_wedge_14x.png'); shutil.copy('h_bore.png','overlay_bore_24x.png')
# ---------------- validation
req=['mask_fan.png','mask_ignore.png','contour_fan.json','hub.json','hub_edges.npz','blades.json','loose_blade.json','mask_loose_blade.png','strips.json','strips_label.png','stub.json','scale.json','loose_blade_outline_mm.json','strips_outline_mm.json','scene.json']
for f in req:
    ok=os.path.exists(f); extra=''
    if f.endswith('.json'): d=json.load(open(f)); extra=f'keys={list(d.keys())[:8]}'
    if f.endswith('.png'): m=cv2.imread(f,cv2.IMREAD_UNCHANGED); extra=f'shape={m.shape} dtype={m.dtype} values={np.unique(m)[:10].tolist()}'
    if f.endswith('.npz'): z=np.load(f); extra={k:z[k].shape for k in z.files}
    print(('OK ' if ok else 'MISSING ')+f,extra)
# mask vs contour consistency
m=cv2.imread('mask_fan.png',0)>0
big=np.zeros((H*4,W*4),np.uint8); cv2.fillPoly(big,[np.round((C+0.5)*4-0.5).astype(np.int32).reshape(-1,1,2)],255)
pm=cv2.resize(big,(W,H),interpolation=cv2.INTER_AREA)>=128
print('mask vs contour polygon: xor px',int((m^pm).sum()),'of',int(m.sum()))
lab=cv2.imread('strips_label.png',0); ml=cv2.imread('mask_loose_blade.png',0)>0
print('overlap fan/strips/loose:',int((m&(lab>0)).sum()),int((m&ml).sum()),int(((lab>0)&ml).sum()))
sc=json.load(open('scene.json')); sc['files']=sorted(f for f in os.listdir('.') if f.endswith(('.json','.npz')) or f.startswith(('mask_','overlay_','strips_label'))); json.dump(sc,open('scene.json','w'),indent=1)
print(len(sc['files']),'files indexed')

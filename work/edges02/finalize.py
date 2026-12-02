"""Write edges.json, edge_map.png (+ variant), overlay tiles and full overlay."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
import pickle, time, datetime
A=pickle.load(open('assembled.pkl','rb'))
polylines,aux,distractors,auto=A['polylines'],A['aux'],A['distractors'],A['auto']
img=load(); mask=load_mask(); H,W=mask.shape
er=cv2.erode(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
hub=json.load(open(SCENE+'/hub.json')); hedges=np.load(SCENE+'/hub_edges.npz')
cont=np.array(json.load(open(SCENE+'/contour_fan.json'))['points'])
# ---------------- edge map ----------------
def splat(Aimg,pts,amp,sigma=0.8):
    pts=np.asarray(pts,float); amp=np.broadcast_to(np.asarray(amp,float),(len(pts),))
    for (u,v),a in zip(pts,amp):
        iu,iv=int(round(u)),int(round(v))
        for y in range(iv-3,iv+4):
            if y<0 or y>=H: continue
            for x in range(iu-3,iu+4):
                if x<0 or x>=W: continue
                val=a*np.exp(-((x-u)**2+(y-v)**2)/(2*sigma*sigma))
                if val>Aimg[y,x]: Aimg[y,x]=val
def amp_of(c): return 255*np.minimum(1.0,(np.abs(c)/25.0)**0.5)
E=np.zeros((H,W),np.float32)
for d in polylines:
    if not d['measured']: continue
    p=resample(np.array(d['points']),0.25)
    splat(E,p,amp_of(d['contrast_Lstar']))
E_nohub=E.copy()
ring_names=['recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore','bore_flat']
Ls=Lsm(1.0); gy,gx=np.gradient(Ls)
ring_info={}
for k in ring_names:
    p=hedges[k]
    g=np.hypot(samp(gx,p),samp(gy,p)); nx=samp(gx,p)/np.maximum(g,1e-6); ny=samp(gy,p)/np.maximum(g,1e-6)
    c=samp(Lsm(0.7),p+2.5*np.stack([nx,ny],1))-samp(Lsm(0.7),p-2.5*np.stack([nx,ny],1))
    ring_info[k]={'n_points':int(len(p)),'median_contrast_Lstar':round(float(np.median(np.abs(c))),2)}
    pd=resample(p,0.25) if np.all(np.hypot(*np.diff(p,axis=0).T)<3) else p
    cd=np.interp(np.linspace(0,1,len(pd)),np.linspace(0,1,len(p)),np.abs(c))
    splat(E,pd,amp_of(cd))
# distractor mask
D=np.zeros((H,W),np.uint8)
for d in distractors:
    p=np.array(d['points'],float)
    if d['type']=='marker_ink' and len(p)>=4: cv2.fillPoly(D,[np.round(p).astype(np.int32)],1)
    elif d['type'] in('dirt_or_ink_speck',): cv2.circle(D,(int(round(p[0,0])),int(round(p[0,1]))),3,1,-1)
    elif d['type']=='ink_or_scratch': cv2.line(D,tuple(np.round(p[0]).astype(int)),tuple(np.round(p[-1]).astype(int)),1,3)
for Em,name in ((E,'edge_map.png'),(E_nohub,'edge_map_no_hub_rings.png')):
    Em=Em.copy(); Em[er==0]=0; Em[D>0]=0
    atomic_imwrite(os.path.join(OUT,name),np.clip(np.round(Em),0,255).astype(np.uint8))
Efin=E.copy(); Efin[er==0]=0; Efin[D>0]=0
print('edge map nonzero px:',int((Efin>8).sum()))
# ---------------- overlays ----------------
CC={'hub_over_blade':(0,0,255),'blade_over_hub':(0,140,255),'root_line':(0,200,0),'rim_face':(255,200,0),'other':(0,230,230),'cut_scar':(255,0,255)}
def ellp(e,n=720):
    t=np.linspace(0,2*np.pi,n); th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th); x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
def overlay(name,u0,v0,u1,v1,z,labels=True,gstep=10):
    c,org=crop_zoom(img,u0,v0,u1,v1,z); grid(c,org,z,gstep,(150,150,150))
    draw_poly(c,cont,org,z,(255,120,60),1,True)
    for e in hub['features']:
        if e.get('cx') is not None and e['name'] not in('wall_silhouette_far','wall_bottom_rim','bore_outer_ring'): draw_poly(c,ellp(e),org,z,(200,160,100),1,True)
    for d in distractors:
        p=np.array(d['points'],float)
        if len(p)==1:
            q=to_zoom(p,org,z)[0]
            if 0<=q[0]<c.shape[1] and 0<=q[1]<c.shape[0]: cv2.circle(c,(int(q[0]),int(q[1])),int(2.5*z),(128,128,128),1,cv2.LINE_AA)
        else: draw_poly(c,p,org,z,(128,128,128),1)
    for d in aux: draw_poly(c,np.array(d['points']),org,z,(160,60,160),1)
    for d in polylines:
        p=np.array(d['points'],float); col=CC[d['class']]
        if p[:,0].max()<u0 or p[:,0].min()>u1 or p[:,1].max()<v0 or p[:,1].min()>v1: continue
        if d['measured']: draw_poly(c,p,org,z,col,1)
        else:
            for q in to_zoom(p[::3],org,z): cv2.circle(c,(int(round(q[0])),int(round(q[1]))),1,col,-1)
        if labels:
            ins=(p[:,0]>=u0)&(p[:,0]<u1)&(p[:,1]>=v0)&(p[:,1]<v1)
            if ins.any():
                q=to_zoom(p[ins][ins.sum()//2],org,z)
                cv2.putText(c,d['name'],(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.42,(0,0,0),3,cv2.LINE_AA)
                cv2.putText(c,d['name'],(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.42,col,1,cv2.LINE_AA)
    atomic_imwrite(os.path.join(OUT,name),c)
tiles=[]; k=0
for v0 in (110,245,380,515):
    for u0 in (80,280,480):
        tiles.append((k,u0,v0,u0+200,v0+136,5)); k+=1
for (u0,v0,u1,v1) in ((265,225,405,345),(395,225,535,345),(265,335,405,455),(395,335,535,455),(265,425,405,545),(395,425,535,545)):
    tiles.append((k,u0,v0,u1,v1,8)); k+=1
for (k,u0,v0,u1,v1,z) in tiles: overlay('overlay_tile_%d.png'%k,u0,v0,u1,v1,z)
overlay('overlay_full.png',70,100,690,655,3,gstep=50)
pickle.dump(dict(tiles=tiles,ring_info=ring_info),open('tiles.pkl','wb'))
print('tiles',len(tiles))

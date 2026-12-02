# verification overlays
import cv2, numpy as np, json
from ell import *
im=cv2.imread('/home/user/fan-cad/photos/01.png')
c=np.load('contour_final_tmp.npy')
hub=json.load(open('hub.json')); E=dict(np.load('hub_edges.npz')); bl=json.load(open('blades.json')); ru=json.load(open('ruler.json'))
ign=cv2.imread('mask_ignore.png',0)
def zoom(box,S,interp=cv2.INTER_CUBIC):
    u0,v0,u1,v1=box; return cv2.resize(im[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=interp)
def T(p,box,S): return np.round(((np.asarray(p,float).reshape(-1,2)-[box[0],box[1]]+0.5)*S-0.5)*16).astype(np.int32)
def poly(img,p,box,S,col,closed=False,th=1): cv2.polylines(img,[T(p,box,S)],closed,col,th,cv2.LINE_AA,shift=4)
def dot(img,p,box,S,col,r=2):
    for q in T(p,box,S): cv2.circle(img,(int(q[0]),int(q[1])),r*16,col,-1,cv2.LINE_AA,shift=4)
def ring(img,p,box,S,col,r=6):
    for q in T(p,box,S): cv2.circle(img,(int(q[0]),int(q[1])),r*16,col,1,cv2.LINE_AA,shift=4)
# ---- mask outline 4x (fan region)
box=(100,290,850,990); S=4
big=zoom(box,S)
tint=cv2.resize(ign[box[1]:box[3],box[0]:box[2]],None,fx=S,fy=S,interpolation=cv2.INTER_NEAREST)>0
big[tint]=(0.6*big[tint]+0.4*np.array([255,0,255])).astype(np.uint8)
poly(big,c,box,S,(0,0,255),True)
for b in bl['blades']:
    ring(big,[b['tip']['u'],b['tip']['v']],box,S,(0,255,0),8)
    for k in ('ccw_side','cw_side'): ring(big,[b['junctions'][k]['u'],b['junctions'][k]['v']],box,S,(255,128,0),6)
    q=T([b['tip']['u'],b['tip']['v']],box,S)[0]//16; cv2.putText(big,str(b['index']),(int(q[0])-40,int(q[1])+60 if q[1]<400 else int(q[1])-30),cv2.FONT_HERSHEY_SIMPLEX,1.6,(0,160,0),3)
    if b['highlight_line']: poly(big,b['highlight_line']['polyline'],box,S,(0,200,255))
    if b['root_attachment']: poly(big,[b['root_attachment']['upper'],b['root_attachment']['lower']],box,S,(255,255,0))
cv2.imwrite('overlay_mask_outline_4x.png',big)
cv2.imwrite('overlay_mask_outline_1x.png',cv2.resize(big,None,fx=0.25,fy=0.25,interpolation=cv2.INTER_AREA))
def tile(name,u0,v0,u1,v1): cv2.imwrite(name,big[(v0-box[1])*S:(v1-box[1])*S,(u0-box[0])*S:(u1-box[0])*S])
tile('overlay_mask_tile_b5.png',160,380,420,620); tile('overlay_mask_tile_b0b1.png',420,300,680,530); tile('overlay_mask_tile_b1tip.png',640,400,840,640)
tile('overlay_mask_tile_b3.png',340,700,600,960); tile('overlay_mask_tile_b4.png',120,620,420,860); tile('overlay_mask_tile_b2.png',560,600,830,870)
# ---- hub 4x
box=(330,440,640,780); S=4
hb=zoom(box,S)
cols={'wall_silhouette_far':(0,0,255),'wall_bottom_rim':(0,128,255),'shoulder_inner':(180,180,0),'shoulder_highlight_near':(0,255,255),'recess_top_edge':(0,200,0),'recess_floor_edge':(255,0,0),'boss_base':(255,0,255),'boss_top_edge':(255,128,0),'bore':(0,0,160)}
tt=np.radians(np.arange(0,360.5,0.5))
for f in hub['features']:
    p=(f['cx'],f['cy'],f['a'],f['b'],f['theta_deg']); col=cols[f['name']]
    poly(hb,ellipse_points(p,tt),box,S,col,True)
    if f['name'] in E: dot(hb,E[f['name']],box,S,col,1)
for d in hub['dimples']['centres']: ring(hb,[d['u'],d['v']],box,S,(0,0,0),7)
for tl in hub['hub_wall_tangent_lines']: poly(hb,tl['points'],box,S,(255,255,255),False,2)
for pch in hub['marks']['outline_patches_on_wall']:
    poly(hb,pch.get('corners_px',pch.get('faint_line_px')),box,S,(128,0,128),'corners_px' in pch)
bx=hub['marks']['handwriting']['bbox_text']; cv2.rectangle(hb,tuple(int(x) for x in T([bx[0],bx[1]],box,S)[0]//16),tuple(int(x) for x in T([bx[2],bx[3]],box,S)[0]//16),(100,100,100),1)
y=24
for k,col in cols.items(): cv2.putText(hb,k,(8,y),cv2.FONT_HERSHEY_SIMPLEX,0.55,col,2); y+=22
cv2.imwrite('overlay_hub_4x.png',hb)
h=hb.shape[0]; cv2.imwrite('overlay_hub_4x_top.png',hb[:h//2+40]); cv2.imwrite('overlay_hub_4x_bottom.png',hb[h//2-40:])
# ---- ruler 4x
Hr=np.array(ru['homography_rule_to_image']['matrix'])
def ap(x,fr): q=Hr@np.array([x,fr,1.0]); return q[:2]/q[2]
for nm,box in (('left',(215,1000,515,1108)),('right',(500,1000,810,1108))):
    S=4; rb=zoom(box,S)
    poly(rb,[ap(-0.1,0),ap(6.1,0)],box,S,(0,255,255)); poly(rb,[ap(-0.1,1),ap(6.1,1)],box,S,(0,255,255))
    for k in range(0,7): poly(rb,[ap(k,0),ap(k,1)],box,S,(0,0,255) if 1<=k<=5 else (255,0,255))
    fam_len={'top32':(0.0,0.06),'top16':(0.0,0.08),'bot10':(1.0,0.92),'bot_inch':(1.0,0.90),'inch_top_deep':(0.24,0.33),'inch_bot_deep':(0.70,0.78)}
    for tk in ru['ticks']:
        f0,f1=fam_len[tk['family']]; poly(rb,[ap(tk['value_in'],f0),ap(tk['value_in'],f1)],box,S,(0,255,0))   # fitted position of that graduation
        dot(rb,[tk['u'],tk['v']],box,S,(255,0,0),1)                                                             # measured tick centre
    cv2.imwrite(f'overlay_ruler_4x_{nm}.png',rb)
print('overlays written')

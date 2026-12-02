import shutil
from verify_common import *
Hj=json.load(open(D+'hub.json')); fa={f['name']:f for f in Hj['features']}; Z=np.load(D+'hub_edges.npz')
def ell_pts(f,step=0.5):
    t=np.radians(np.arange(0,360,step)); th=np.radians(f['theta_deg']); x=f['a']*np.cos(t); y=f['b']*np.sin(t)
    return np.c_[f['cx']+x*np.cos(th)-y*np.sin(th),f['cy']+x*np.sin(th)+y*np.cos(th)]
cols=dict(wall_silhouette_far=(0,0,255),wall_bottom_rim=(0,0,160),shoulder_inner=(160,160,160),shoulder_highlight_near=(200,200,0),recess_top_edge=(0,128,255),recess_floor_edge=(0,200,0),boss_base=(255,0,255),boss_top_edge=(255,128,0),bore=(0,255,255))
def render(u0,v0,u1,v1,S,pts=True,only=None):
    big,tf=crop_up(u0,v0,u1,v1,S)
    for nm,col in cols.items():
        if only and nm not in only: continue
        dots(big,tf,ell_pts(fa[nm]),col,0.6)
        if pts and nm in Z.files: dots(big,tf,Z[nm][::2],tuple(int(c*0.6) for c in col),1.1)
    y=14
    for nm,col in cols.items():
        if only and nm not in only: continue
        cv2.putText(big,nm,(5,y),cv2.FONT_HERSHEY_SIMPLEX,0.42,col,1,cv2.LINE_AA); y+=14
    return big
for fn,args in (('overlay_hub_4x.png',(335,460,630,750,4)),('overlay_hub_4x_top.png',(335,460,630,605,4)),('overlay_hub_4x_bottom.png',(335,595,630,750,4))):
    if os.path.exists(D+fn) and not os.path.exists(D+fn+'.orig'): shutil.copy2(D+fn,D+fn+'.orig')
    atomic_png(render(*args),D+fn)
fn='overlay_bore_16x.png'
if os.path.exists(D+fn) and not os.path.exists(D+fn+'.orig'): shutil.copy2(D+fn,D+fn+'.orig')
big,tf=crop_up(461,565,501,605,16); dots(big,tf,ell_pts(fa['bore'],2),(0,0,255),1.2); dots(big,tf,Z['bore'],(0,255,0),1.5); dots(big,tf,Z['bore_flat'],(0,255,255),1.5)
atomic_png(big,D+fn)
# verification views: recess only, 6x, without data points, split left/right halves for looking
v=render(375,495,590,690,6,pts=False,only=('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore'))
cv2.imwrite(D+'verify_tiles/final_recess_6x.png',v)
for nm,(u0,v0,u1,v1) in dict(R=(530,520,590,680),L=(378,520,438,680),T=(400,498,560,540),Bm=(400,640,560,690)).items():
    cv2.imwrite(D+'verify_tiles/final_recess_%s.png'%nm,render(u0,v0,u1,v1,8,pts=False,only=('recess_top_edge','recess_floor_edge')))

# short process clip of this step (real intermediate outputs, captioned) -> process_clip/edges05_process.mp4
from lib import *
import pickle, subprocess, json
from tiles_cand import tile
from ov_final import draw
img,lab=load()
W,H=1280,720
def frame(im,cap,sub=''):
    h,w=im.shape[:2]; s=min((W-40)/w,(H-110)/h); r=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
    f=np.full((H,W,3),24,np.uint8); y0=90+(H-110-r.shape[0])//2; x0=(W-r.shape[1])//2
    f[y0:y0+r.shape[0],x0:x0+r.shape[1]]=r
    cv2.putText(f,cap,(24,38),cv2.FONT_HERSHEY_SIMPLEX,0.85,(255,255,255),2,cv2.LINE_AA)
    if sub: cv2.putText(f,sub,(24,70),cv2.FONT_HERSHEY_SIMPLEX,0.55,(190,190,190),1,cv2.LINE_AA)
    return f
box=(120,135,830,815)
_ej=json.load(open(OUT+'edges.json')); _nk=sum(1 for p in _ej['polylines'] if not p.get('on_silhouette')); _nd=len(_ej['distractors']); _nc=len(pickle.load(open(OUT+'cands.pkl','rb')))
frames=[]
frames.append(frame(img[box[1]:box[3],box[0]:box[2]],'1. Photo 05: fan with two blades sawn off','goal: every visible edge INSIDE the outline, to sub-pixel accuracy'))
L=lab[...,0]; d=(L-cv2.GaussianBlur(L,(0,0),4.0))[box[1]:box[3],box[0]:box[2]]
frames.append(frame(cv2.cvtColor((127.5+127.5*d/4).clip(0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR),'2. Local-contrast image','white-on-white edges differ by only 2-8 lightness units out of 100'))
tile(box[0],box[1],box[2],box[3],2,OUT+'process_clip/_cand.png','ESNVR',1.5,False)
frames.append(frame(cv2.imread(OUT+'process_clip/_cand.png'),'3. Automatic candidates: %d sub-pixel edge and line chains'%_nc,'Canny-type steps (green/orange/yellow) and Steger ridges/valleys (magenta/blue) at two scales'))
draw(box[0],box[1],box[2],box[3],2,OUT+'process_clip/_final.png',labels=False)
frames.append(frame(cv2.imread(OUT+'process_clip/_final.png'),'4. Classified by inspection of zoomed tiles: %d geometric edges kept, %d distractors listed'%(_nk,_nd),'blue hub outline over blades, red root line, magenta saw stub, green mould lines, cyan rim bands; thin red = rejected'))
draw(535,550,645,640,8,OUT+'process_clip/_stub.png',labels=False,dis=False)
frames.append(frame(cv2.imread(OUT+'process_clip/_stub.png'),'5. Sawn stub of a removed blade (8x): its inner outline is the blade root line on the hub wall','snapped to the gradient maximum along the normal, scatter below 0.1 px'))
draw(400,578,515,638,8,OUT+'process_clip/_root.png',labels=False,dis=False)
frames.append(frame(cv2.imread(OUT+'process_clip/_root.png'),'6. Root of an intact blade (8x): crease line, blade edge over the wall, mould witness lines','two axial witness lines found 60 degrees apart confirm the 6-blade pattern'))
draw(555,325,640,395,10,OUT+'process_clip/_hub.png',labels=False,dis=False)
frames.append(frame(cv2.imread(OUT+'process_clip/_hub.png'),'7. Self-check that caught an error: hub outline over a blade (10x)','first trace locked onto the shoulder shading 3 px inside; comparing with the fitted hub ellipse exposed it'))
em=cv2.imread(OUT+'edge_map.png',0)[box[1]:box[3],box[0]:box[2]]
frames.append(frame(cv2.cvtColor(255-cv2.dilate(em,np.ones((2,2),np.uint8)),cv2.COLOR_GRAY2BGR),'8. Result: edge-strength map of geometric interior edges','what the CAD model projection will be scored against (plus the outer silhouette)'))
for i,f in enumerate(frames): cv2.imwrite(OUT+'process_clip/frame_%02d.png'%i,f)
lst=''.join("file 'frame_%02d.png'\nduration 2.2\n"%i for i in range(len(frames)))+"file 'frame_%02d.png'\n"%(len(frames)-1)
open(OUT+'process_clip/list.txt','w').write(lst)
r=subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-i','list.txt','-vf','fps=15,format=yuv420p','-c:v','libx264','-crf','20','edges05_process.mp4'],cwd=OUT+'process_clip',capture_output=True,text=True)
print(r.returncode,r.stderr[-400:]); print(len(frames),'frames')

"""Short process clip for this step (stills with captions): photo -> candidates -> guided tracing check -> classified overlay -> edge map."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from lib import *
import subprocess
W_,H_=1280,720
def frame(path_or_img,caption,k):
    im=cv2.imread(path_or_img) if isinstance(path_or_img,str) else path_or_img
    if im.ndim==2: im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGR)
    s=min(W_/im.shape[1],(H_-60)/im.shape[0]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LANCZOS4)
    c=np.zeros((H_,W_,3),np.uint8); y0=(H_-60-im.shape[0])//2; x0=(W_-im.shape[1])//2
    c[y0:y0+im.shape[0],x0:x0+im.shape[1]]=im
    cv2.putText(c,caption,(20,H_-22),cv2.FONT_HERSHEY_SIMPLEX,0.75,(255,255,255),2,cv2.LINE_AA)
    cv2.imwrite(os.path.join(OUT,'clip_%02d.png'%k),c)
img=load()
frame(img[100:655,70:690],'1/5  Photo 02: fan with two blades sawn off - find the edges inside the outline',0)
frame('clip_cands.png','2/5  395 automatic sub-pixel edge and line candidates (Canny + Steger, two scales)',1)
frame('k_sl2.png','3/5  Each feature re-traced from seeds, snapped to the gradient maximum, checked at 12-24x',2)
frame('overlay_full.png','4/5  Classified: hub outline, root line, rim faces, saw scars, patch outline; grey = distractors',3)
frame('z_edge_map_view.png','5/5  edge_map.png: strength of geometric interior edges for the CAD overlay fit',4)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','0.4','-i',os.path.join(OUT,'clip_%02d.png'),'-vf','fps=25,format=yuv420p','-c:v','libx264','-crf','23',os.path.join(OUT,'process_clip.tmp.mp4')],check=True)
os.replace(os.path.join(OUT,'process_clip.tmp.mp4'),os.path.join(OUT,'process_clip.mp4'))

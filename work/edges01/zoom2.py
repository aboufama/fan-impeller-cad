import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import zoom
img = load_img().astype(np.float32)
def rend(lo,hi,g=1.0): return (255*np.clip((img-lo)/(hi-lo),0,1)**g).astype(np.uint8)
zoom.A = rend(110,245,1.0); zoom.B = rend(170,250,1.0)
R = dict(q_b3patch=(512,700,50,45,14), q_b4patch=(380,690,50,50,14), q_b21=(598,605,72,36,10), q_b4rootline=(350,645,50,65,12))
for k,v in R.items(): zoom.zoom(k,*v,tick=5)

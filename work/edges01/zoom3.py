import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import zoom
B = json.load(open(SC+'/blades.json'))
ml = B['blades'][3]['marker_lines']
print({k:(v if k!='lines' else '...') for k,v in ml.items()})
polys=[]
for l in ml['lines']:
    print(l['index'], {k:(v if k!='centre_line' else (len(v), v[0], v[-1])) for k,v in l.items()})
    polys.append((np.array(l['centre_line']),(0,255,0)))
img = load_img().astype(np.float32)
zoom.A = (255*np.clip((img-60)/(250-60),0,1)).astype(np.uint8)
zoom.zoom('b3_markers',355,738,210,220,5,polys=[],both=False,tick=10)
zoom.zoom('b3_markers_prev',355,738,210,220,5,polys=polys,both=False,tick=10)

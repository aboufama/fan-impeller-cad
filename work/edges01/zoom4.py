import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import zoom, pickle
from trace import *
img = load_img().astype(np.float32); L = load_L()
zoom.A = (255*np.clip((img-150)/(245-150),0,1)).astype(np.uint8)
zoom.zoom('q4b',358,664,38,42,18,both=False,tick=2)
R = pickle.load(open(OUT+'/feat1.pkl','rb'))
g = R['root_line_4']['guide']; n = normals(g)
D = np.arange(-8,8.01,0.5)
for i in (15,20,25,30,35,40,45,50):
    P = g[i][None]+D[:,None]*n[i][None]
    print(i, np.round(g[i],1), ' '.join('%5.1f'%x for x in samp(L,P,order=3)))
print('D   ', ' '.join('%5.1f'%x for x in D))

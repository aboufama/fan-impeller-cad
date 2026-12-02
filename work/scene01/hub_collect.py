# collect final edge point sets for all hub features -> hub_edges.npz
import numpy as np, cv2
from ell import *
from hubtrace import trace, arcs, g
from hubtrace2 import collect, fit_constrained
c=np.load('contour_final_tmp.npy')
R={}
R['recess_top_edge']=collect((480,589.3,93,82.3,-4),[(arcs((20,160)),3,'dark',1.5),(arcs((200,340)),2.5,'grad',0.6)],name='recess_top_edge')
pt=R['recess_top_edge']['p']; sh=(pt[3]/pt[2],pt[4])
R['recess_floor_edge']=collect((pt[0],pt[1]+7.5,pt[2],pt[3],pt[4]),[(arcs((195,345)),3,'dark',1.5)],shape=sh,name='recess_floor_edge')
R['boss_top_edge']=collect((479.9,585.3,42.45,37.8,-4),[(arcs((0,360)),4,'grad-',0.8)],name='boss_top_edge')
R['boss_base']=collect((479,591.3,51.6,45.7,-4),[(arcs((0,180)),4,'grad+',0.5)],shape=sh,name='boss_base')
R['wall_silhouette_far']=collect((480.7,596.4,133,120,-5),[(arcs((185,355)),4,'grad',1.0)],name='wall_silhouette_far',iters=4)
# near-side shoulder highlight (bright ridge)
R['shoulder_highlight_near']=collect((481,593,127,113,-5),[(arcs((15,165)),5,'bright',2.0)],shape=sh,name='shoulder_highlight_near')
E={k:v['pts'][v['sel']] for k,v in R.items()}
# split recess_top_edge into near-line and far-boundary sets (for documentation)
E['wall_bottom_rim_left']=c[317:343]       # between marked-blade root corner and the kink
E['wall_bottom_rim_right']=c[3209:3243]
E['wall_bottom_rim_left_beyond_kink']=c[348:377]
E['wall_side_left_gap45']=c[963:1021]
E['silhouette_gap50_contour']=c[1514:1564]
E['silhouette_gap01_contour']=c[2045:2060]
bc=np.load('bore_contour.npy'); bf=np.load('bore_fit.npy',allow_pickle=True).item()
E['bore']=bc[bf['sel']]; E['bore_flat']=bc[(~bf['sel'])&(bf['d']<0)]
np.savez('hub_edges.npz',**E)
np.save('hub_fits2d.npy',{k:dict(p=v['p'],rms=v['rms'],cov=v['cov'],n=int(v['sel'].sum())) for k,v in R.items()},allow_pickle=True)
for k,v in E.items(): print(k,len(v))

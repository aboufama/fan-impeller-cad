import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
from show import check
import pickle
hub=json.load(open(SCENE+'/hub.json')); far=[f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
bl=json.load(open(SCENE+'/blades.json'))['blades']
F={}
# blade 0: hub far silhouette between its two junctions (travel left->right; hub is on the right-hand side of travel => L increases toward +normal?)
j0=bl[0]['junction_first']; j1=bl[0]['junction_last']
seed=ellipse_pts(far,(j0['u'],j0['v']),(j1['u'],j1['v']),120)
r=snap(seed,'edge',polarity=+1,win=3,sigma=1.0,lam=3.0); F['hub_over_blade_0']=r
print('b0',len(r['points']),r['contrast'].mean(),r['roughness'],r['hit_window_edge'].sum())
pickle.dump(F,open('F_hub0.pkl','wb'))
check('k_hob0.png',{'hob0':r['points'],'seed':seed},285,235,410,300,10,side_by_side=False)
check('k_hob0_raw.png',{},285,235,410,300,10,side_by_side=False)

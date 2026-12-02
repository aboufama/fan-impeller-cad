import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
import zoom
img = load_img(); L = load_L(img)
hub = json.load(open(SC+'/hub.json'))
E = [f for f in hub['features'] if f['name']=='wall_silhouette_far'][0]
def ell_pts(E, t):
    th = np.deg2rad(E['theta_deg']); c,s = np.cos(th),np.sin(th)
    x = E['a']*np.cos(t); y = E['b']*np.sin(t)
    return np.stack([E['cx']+c*x-s*y, E['cy']+s*x+c*y],1)
def ell_t(E, p):
    t = np.linspace(0,2*np.pi,7200,endpoint=False); q = ell_pts(E,t)
    return t[np.argmin(np.hypot(q[:,0]-p[0], q[:,1]-p[1]))]
def arc(p0,p1):
    t0=ell_t(E,p0); t1=ell_t(E,p1)
    if t1<t0: t1+=2*np.pi
    return ell_pts(E, np.linspace(t0,t1,int((t1-t0)*E['a'])+2))
F = {}
F['hub_over_blade_5'] = dict(guide=arc((345.0,588.8),(384.3,511.6)), mode='edge', hw=3.0, sigma=1.0, sign=0)
F['hub_over_blade_0'] = dict(guide=arc((432.7,483.0),(557.6,495.0)), mode='edge', hw=3.0, sigma=1.0, sign=0)
F['hub_over_blade_1'] = dict(guide=arc((573.8,506.0),(614.6,621.0)), mode='edge', hw=3.0, sigma=1.0, sign=0)
F['root_line_2'] = dict(guide=[(613.5,627),(611,640),(608,652),(603,665),(597,679),(589,694),(581,706),(574.5,715)], mode='dark', hw=3.5, sigma=1.2)
F['root_line_3'] = dict(guide=[(447,743.5),(460,744.5),(475,743),(485,740),(495,736),(505,731.5),(515,728),(525,723.5),(532,720.5)], mode='edge', hw=3.0, sigma=1.0, sign=+1)
F['root_line_4'] = dict(guide=[(357.5,657),(361,666),(366,676),(372,683.5),(380,691),(388,697.5),(395,703)], mode='dark', hw=3.0, sigma=1.2)
F['blade_over_hub_3'] = dict(guide=[(536.6,734.6),(535,728),(533,721)], mode='edge', hw=2.5, sigma=0.8, sign=0)
F['blade_over_blade_2_1'] = dict(guide=[(614.5,623.3),(620,623.2),(627,623.5),(634,623.6)], mode='edge', hw=2.5, sigma=0.8, sign=0)
F['patch3_top'] = dict(guide=[(533,720.5),(539,716),(545,711.8)], mode='dark', hw=2.5, sigma=1.0)
F['patch3_right'] = dict(guide=[(546,712),(547.5,718),(549,723),(550,727.5)], mode='dark', hw=2.5, sigma=1.0)
F['patch4'] = dict(guide=[(397,704),(404,706),(408,708.5),(411,712),(413,717),(415,722),(417,727),(419.5,732)], mode='dark', hw=2.5, sigma=1.0)
R = {}
for k,f in F.items():
    r = trace(L, f['guide'], f['mode'], f['hw'], f['sigma'], f.get('sign',0), lam=f.get('lam',1.0))
    R[k]=r
    print('%-22s n=%3d  d: mean %+.2f  min %+.2f max %+.2f  atlimit %d  score med %.2f min %.2f  rough %.2f'%(k,len(r['pts']),r['d'].mean(),r['d'].min(),r['d'].max(),r['at_limit'].sum(),np.median(r['score']),r['score'].min(),roughness(r['d'])))
import pickle; pickle.dump(R, open(OUT+'/feat1.pkl','wb'))
imgf = img.astype(np.float32)
zoom.A = (255*np.clip((imgf-120)/(250-120),0,1)).astype(np.uint8)
def show(name, u0,v0,w,h,s, keys):
    polys=[]
    for k in keys:
        polys.append((R[k]['guide'],(0,160,255)))
        polys.append((R[k]['pts'],(0,255,0)))
    zoom.zoom(name,u0,v0,w,h,s,polys=polys,both=False,tick=10)
show('f_hob5',335,500,60,100,10,['hub_over_blade_5'])
show('f_hob0',425,465,140,40,8,['hub_over_blade_0'])
show('f_hob1',565,495,60,135,8,['hub_over_blade_1','blade_over_blade_2_1'])
show('f_root2',565,615,60,110,9,['root_line_2','blade_over_blade_2_1'])
show('f_root3',440,705,115,45,9,['root_line_3','blade_over_hub_3','patch3_top','patch3_right'])
show('f_root4',350,645,75,95,10,['root_line_4','patch4'])

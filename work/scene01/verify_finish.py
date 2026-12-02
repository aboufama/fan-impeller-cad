# Writes verify_contour_quality.json, checks key/format preservation, then writes verify_report.json LAST.
from verify_common import *
from scipy import ndimage as ndi
import hashlib,time
c=np.array(json.load(open(D+'contour_fan.json'))); N=len(c)
o=np.load(D+'verify_outer_orig.npy'); e=np.load(D+'verify_edge_orig.npy')
ign=cv2.imread(D+'mask_ignore.png',0)>0; ig=ndi.map_coordinates(ign.astype(np.float32),[c[:,1],c[:,0]],order=0)>0
d_lin=o[:,0]; d_gam=o[:,4]; npk=o[:,3]
two=(np.nan_to_num(npk)>=2)|(np.abs(np.nan_to_num(e[:,0])-np.nan_to_num(e[:,1]))>0.6)
two=ndi.binary_closing(two,iterations=3)
sig=np.full(N,0.3); sig[two]=0.7; sig[np.abs(np.nan_to_num(d_lin))>0.5]=1.0; sig[~np.isfinite(d_lin)]=1.0; sig[ig]=2.0
ok=np.isfinite(d_lin)&~ig&(o[:,2]>0.12); okg=np.isfinite(d_gam)&~ig&(o[:,6]>0.15)
bias=dict(linear_light=dict(mean=round(float(d_lin[ok].mean()),3),std=round(float(d_lin[ok].std()),3),median=round(float(np.median(d_lin[ok])),3),n=int(ok.sum())),
          gamma_srgb=dict(mean=round(float(d_gam[okg].mean()),3),std=round(float(d_gam[okg].std()),3),median=round(float(np.median(d_gam[okg])),3),n=int(okg.sum())))
runs=[]; lab,k=ndi.label(two&~ig)
for j in range(1,k+1):
    idx=np.nonzero(lab==j)[0]
    if len(idx)>=8: runs.append([int(idx[0]),int(idx[-1])])
f=lambda a:[None if not np.isfinite(x) else round(float(x),2) for x in a]
atomic_json(dict(photo='01',note='Independent sub-pixel edge check of contour_fan.json (which was left unchanged). Offsets are along the outward normal, in px: independent edge estimate minus contour (negative = the contour lies OUTSIDE the independent edge). d_linear = gradient maximum of the colour-projected profile in linear light (outermost step); d_gamma = same in sRGB-encoded values. two_step = stretches where the blade edge shows an intermediate tinted band (rounded/low blade edge lit by bench bounce light, 1.5-3 px wide) INSIDE the contour followed by a dark contact shadow outside: the contour correctly follows the outer boundary of the plastic there, but its position is soft (+-1 px). sigma_px = suggested per-point standard deviation for a silhouette fit.',
   bias_px=bias,two_step_runs_contour_index=runs,d_linear_px=f(d_lin),d_gamma_px=f(d_gam),two_step=[bool(x) for x in two],in_mask_ignore=[bool(x) for x in ig],sigma_px=[float(x) for x in sig]),D+'verify_contour_quality.json')
print('bias',bias); print('two-step runs',runs, 'fraction',two.mean().round(3))
# ---- format/key preservation checks
def keys(o,p=''):
    s=set()
    if isinstance(o,dict):
        for k,v in o.items(): s.add(p+'/'+k); s|=keys(v,p+'/'+k)
    elif isinstance(o,list) and o and isinstance(o[0],dict):
        for it in o[:1]: s|=keys(it,p+'[]')
    return s
miss={}
for fn in ('hub.json','scale.json','scene.json'):
    a=keys(json.load(open(D+fn+'.orig'))); b=keys(json.load(open(D+fn))); miss[fn]=sorted(a-b); print(fn,'keys removed:',miss[fn],'| added:',len(b-a))
Hn=json.load(open(D+'hub.json')); Ho=json.load(open(D+'hub.json.orig'))
assert [f['name'] for f in Hn['features']]==[f['name'] for f in Ho['features']]
for fo,fn_ in zip(Ho['features'],Hn['features']): assert set(fo)<=set(fn_),(fo['name'],set(fo)-set(fn_))
zo=np.load(D+'hub_edges.npz.orig'); zn=np.load(D+'hub_edges.npz'); assert set(zo.files)==set(zn.files)
unchanged={}
for fn in ('mask_fan.png','mask_ignore.png','contour_fan.json','blades.json','ruler.json'):
    unchanged[fn]=dict(md5=hashlib.md5(open(D+fn,'rb').read()).hexdigest(),mtime=time.strftime('%H:%M:%S',time.localtime(os.path.getmtime(D+fn))))
print(unchanged)
np.save(D+'verify_finish_tmp.npy',dict(bias=bias,runs=runs,miss=miss,unchanged=unchanged),allow_pickle=True)

# widths of the transitions at the root lines (fillet check) + stub band width profile
from snaplib import *
import json, pickle
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
img,lab=load(); L=lab[...,0].astype(np.float64)
E={e['name']:e for e in pickle.load(open('edges_work.pkl','rb'))}
C=np.array(json.load(open(SCENE+'contour_fan.json'))['points'],float)
ds=np.arange(-9,9.01,0.25)
def profs(P,i0,i1):
    N=normals(P); idx=np.arange(i0,i1)
    return np.mean([ndi.map_coordinates(L,[P[i,1]+ds*N[i,1],P[i,0]+ds*N[i,0]],order=3) for i in idx],axis=0)
def w1090(pr,lo_rng,hi_rng):
    a=np.median(pr[(ds>=lo_rng[0])&(ds<=lo_rng[1])]); b=np.median(pr[(ds>=hi_rng[0])&(ds<=hi_rng[1])])
    f=(pr-a)/(b-a); sel=(ds>=min(lo_rng[1],hi_rng[1]))&(ds<=max(lo_rng[0],hi_rng[0]))
    x=ds[sel]; y=f[sel]
    if y[0]>y[-1]: x=x[::-1]; y=y[::-1]
    y=np.maximum.accumulate(y)
    return abs(np.interp(0.9,y,x)-np.interp(0.1,y,x)),a,b
out={}
print('== stub3_band_inner (step: stub face on -n side... check sign)')
P=E['stub3_band_inner']['P']; res=[]
for i0 in range(4,len(P)-12,12):
    pr=profs(P,i0,i0+12)
    w,a,b=w1090(pr,(-4,-2),(5,8))
    res.append([i0,w,a,b]); print(' seg %2d..%2d  L(-n side)=%.1f  L(+n side)=%.1f  10-90%% width=%.2f px   profile:'%(i0,i0+12,a,b,w),pr[::4].round(0))
out['stub3_inner_10_90_width_px']=[round(r[1],2) for r in res]
print('== reference: stub outer edge (contour) and blade-4 ccw edge, 10-90 widths')
def cprof(i0,i1,a_rng,b_rng):
    idx=np.arange(i0,i1); T=np.roll(C,-3,0)-np.roll(C,3,0); T/=np.hypot(T[:,0],T[:,1])[:,None]; N=np.stack([-T[:,1],T[:,0]],1)
    pr=np.mean([ndi.map_coordinates(L,[C[i,1]+ds*N[i,1],C[i,0]+ds*N[i,0]],order=3) for i in idx],axis=0)
    return w1090(pr,a_rng,b_rng),pr
refs=[]
for (i0,i1,nm) in [(1235,1250,'stub outer'),(1255,1270,'stub outer'),(1440,1460,'blade4 ccw edge'),(1500,1520,'blade4 ccw edge'),(2740,2760,'blade0 ccw edge'),(250,270,'hub far silhouette vs bench')]:
    (w,a,b),pr=cprof(i0,i1,(-6,-3),(3,5)); refs.append(w); print(' %s %d..%d: L %.0f -> %.0f, 10-90%% width %.2f px'%(nm,i0,i1,a,b,w))
out['reference_sharp_edge_10_90_width_px']=[round(x,2) for x in refs]
print('== root_line_blade4 (valley)')
P=E['root_line_blade4']['P']; res=[]
for i0 in range(2,len(P)-10,10):
    pr=profs(P,i0,i0+10)
    k0=np.argmin(pr[(ds>=-2)&(ds<=2)]); c=ds[(ds>=-2)&(ds<=2)][k0]; vmin=pr[(ds>=-2)&(ds<=2)][k0]
    left=np.median(pr[(ds>=-6)&(ds<=-3.5)]); right=np.median(pr[(ds>=3.5)&(ds<=6)])
    half_l=0.5*(left+vmin); half_r=0.5*(right+vmin)
    # walk outwards
    xl=c
    for d in ds[ds<c][::-1]:
        if np.interp(d,ds,pr)>=half_l: xl=d; break
    xr=c
    for d in ds[ds>c]:
        if np.interp(d,ds,pr)>=half_r: xr=d; break
    res.append([i0,left,vmin,right,xr-xl])
    print(' seg %2d..%2d (%.0f,%.0f): wall(-n)=%.1f  valley=%.1f  blade(+n)=%.1f  FWHM=%.2f px   profile:'%(i0,i0+10,P[i0+5,0],P[i0+5,1],left,vmin,right,xr-xl),pr[::4].round(0))
out['root4_valley']=[dict(i0=int(r[0]),L_wall=round(r[1],1),L_valley=round(r[2],1),L_blade=round(r[3],1),fwhm_px=round(r[4],2)) for r in res]
# stub band width
Po=C[1186:1300]; tr=cKDTree(Po); P=E['stub3_band_inner']['P']; w,_=tr.query(P)
sq=E['stub3_square_end']['P']
print('== stub band width (inner line -> outer contour): at ccw end %.1f, quartiles %s, at cw end %.1f ; square end length %.1f px'%(w[:4].mean(),np.percentile(w,[25,50,75]).round(1),w[-4:].mean(),np.hypot(*(sq[-1]-sq[0]))))
out['stub3_band_width_px']=dict(along_inner_line_every_8=np.round(w[::8],1).tolist(),at_ccw_end=round(float(w[:4].mean()),1),median=round(float(np.median(w)),1),at_cw_end=round(float(w[-4:].mean()),1),square_end_length_px=round(float(np.hypot(*(sq[-1]-sq[0]))),1))
# straightness and image inclination of the two root lines
for nm in ('stub3_band_inner','root_line_blade4'):
    P=E[nm]['P']; c=P.mean(0); u,s,vt=np.linalg.svd(P-c); d=vt[0]; r=(P-c)@vt[1]
    print('== %s: image direction %.1f deg (from +u toward +v), straight-line rms %.2f px, max dev %.2f px, length %.1f'%(nm,np.rad2deg(np.arctan2(d[1],d[0]))%180,r.std(),np.abs(r).max(),np.hypot(*(P[-1]-P[0]))))
    out[nm+'_line']=dict(direction_deg=round(float(np.rad2deg(np.arctan2(d[1],d[0]))%180),1),rms_px=round(float(r.std()),2),max_dev_px=round(float(np.abs(r).max()),2))
atomic_json(OUT+'fillet_meas.json',out)

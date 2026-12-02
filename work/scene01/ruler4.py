import cv2, numpy as np, json
from scipy import ndimage as ndi, signal, optimize as opt
E=np.load('ruler_edges.npy',allow_pickle=True).item()
kt,kb=E['kt'],E['kb']
strip=np.load('ruler_strip.npy'); S=6
row=lambda f:int(round((f+0.08)*432))
def band_minima(f0,f1,sig=1.5,prom=5):
    p=strip[row(f0):row(f1)].mean(0)
    ps=ndi.gaussian_filter1d(p,sig)
    idx,props=signal.find_peaks(-ps,prominence=prom)
    out=[]
    for j in idx:
        y0,y1,y2=ps[j-1],ps[j],ps[j+1]; den=y0-2*y1+y2
        out.append(225+(j+(0.5*(y0-y2)/den if den>0 else 0))/S)
    return np.array(out),props['prominences']
def vband(u,f): 
    vt=kt[0]*u+kt[1]; vb=kb[0]*u+kb[1]; return vt+f*(vb-vt)
def proj1d(p,x): return (p[0]+p[1]*x)/(1+p[2]*x)
def fit1d(x,u,p0=None):
    if p0 is None: p0=[u[0]-x[0]*95,95,0.0]
    r=opt.least_squares(lambda p: proj1d(p,x)-u,p0,loss='soft_l1',f_scale=0.5); return r.x
obs=[]   # (x_in, f, u, v, family)
# --- D: inch lines in deep bands
inch_top={}; inch_bot={}
mt,pt=band_minima(0.24,0.33,prom=4); mb,pb=band_minima(0.70,0.78,prom=4)
guess_top={1:327.9,2:422.9,3:515.9,4:608.1,5:698.0}; guess_bot={1:325.9,2:421.8,3:516.0,4:609.1,5:700.1}
for k,gu in guess_top.items():
    j=np.argmin(np.abs(mt-gu)); 
    if abs(mt[j]-gu)<1.5: inch_top[k]=mt[j]; obs.append((k,0.285,mt[j],vband(mt[j],0.285),'inch_top_deep'))
for k,gu in guess_bot.items():
    j=np.argmin(np.abs(mb-gu)); 
    if abs(mb[j]-gu)<1.5: inch_bot[k]=mb[j]; obs.append((k,0.74,mb[j],vband(mb[j],0.74),'inch_bot_deep'))
print('inch lines top (f=0.285):',inch_top); print('inch lines bottom (f=0.74):',inch_bot)
# --- A/B: top band f=0.10..0.16
fT=0.13; mT,pT=band_minima(0.10,0.16,prom=5)
# initial 1D map from inch lines at top (approx; lean small between f=.13 and .285)
xi=np.array(sorted(inch_top)); p_top=fit1d(xi,np.array([inch_top[k] for k in xi]),p0=[233,95.5,0.005])
def assign(m,xs,p,tol):
    out=[]
    pred=proj1d(p,xs)
    for x,pu in zip(xs,pred):
        j=np.argmin(np.abs(m-pu))
        if abs(m[j]-pu)<tol: out.append((x,m[j]))
    return np.array(out)
for it in range(3):
    a32=assign(mT,np.arange(1,33)/32,p_top,1.2)
    a16=assign(mT,3+np.arange(0,48)/16,p_top,1.6 if it==0 else 1.2)
    al=np.vstack([a32,a16]); p_top=fit1d(al[:,0],al[:,1],p_top)
res=proj1d(p_top,al[:,0])-al[:,1]
print('top band f=0.13: 32nds used',len(a32),' 16ths used',len(a16),' rms',res.std().round(3),'max',np.abs(res).max().round(2))
for x,u in a32: obs.append((x,fT,u,vband(u,fT),'top32'))
for x,u in a16: obs.append((x,fT,u,vband(u,fT),'top16'))
# --- C: bottom band f=0.84..0.90 : 10ths in 3..6
fB=0.87; mB,pB=band_minima(0.84,0.90,prom=5)
xi=np.array(sorted(inch_bot)); p_bot=fit1d(xi,np.array([inch_bot[k] for k in xi]),p0=[229,96,0.005])
for it in range(3):
    a10=assign(mB,3+np.arange(0,30)/10,p_bot,1.6 if it==0 else 1.2)
    inch=assign(mB,np.array([1.0,2.0]),p_bot,1.5)
    al=np.vstack([a10,inch]); p_bot=fit1d(al[:,0],al[:,1],p_bot)
res=proj1d(p_bot,al[:,0])-al[:,1]
print('bottom band f=0.87: 10ths used',len(a10),'inch(1,2) used',len(inch),' rms',res.std().round(3),'max',np.abs(res).max().round(2))
for x,u in a10: obs.append((x,fB,u,vband(u,fB),'bot10'))
for x,u in inch: obs.append((x,fB,u,vband(u,fB),'bot_inch'))
print('1D maps: top',p_top,'bottom',p_bot)
for x in range(0,7): print(x,'top f=.13 u=%.2f'%proj1d(p_top,x),'bot f=.87 u=%.2f'%proj1d(p_bot,x))
np.save('ruler_obs.npy',np.array(obs,dtype=object),allow_pickle=True)
np.save('ruler_1d.npy',dict(p_top=p_top,p_bot=p_bot,fT=fT,fB=fB),allow_pickle=True)

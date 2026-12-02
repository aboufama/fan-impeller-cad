import numpy as np
from scipy import ndimage as ndi, signal
prof=np.load('ruler_profiles.npy',allow_pickle=True).item()
S=6
def minima(p,sig=1.5,prom=6):
    ps=ndi.gaussian_filter1d(p,sig)
    idx,props=signal.find_peaks(-ps,prominence=prom)
    out=[]
    for j in idx:
        y0,y1,y2=ps[j-1],ps[j],ps[j+1]; den=y0-2*y1+y2
        sub=0.5*(y0-y2)/den if den>0 else 0
        out.append(225+(j+sub)/S)
    return np.array(out),props['prominences']
for k in ('top_a','bot_a','bot_b','top_b'):
    m,pr=minima(prof[k])
    print(k,len(m))
    print(np.round(m,2).tolist())
    print('diffs',np.round(np.diff(m),2).tolist())
print('-----')
strip=np.load('ruler_strip.npy')
row=lambda f:int(round((f+0.08)*432))
for nm,(a,b) in dict(top_c=(0.20,0.30),top_d=(0.27,0.34),bot_c=(0.70,0.80),bot_d=(0.68,0.74),top_b2=(0.13,0.19)).items():
    p=strip[row(a):row(b)].mean(0)
    m,pr=minima(p,prom=5)
    print(nm,len(m)); print(np.round(m,2).tolist()); print(np.round(pr,0).tolist())

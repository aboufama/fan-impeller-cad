import json, numpy as np, cv2, sys
from verify_lib import *
from verify_ell import *
hub=json.load(open(D+'hub.json')); F={f['name']:f for f in hub['features']}
def profiles(name, phis, lo=-8, hi=8, step=0.5, sig=0.5, avg=6):
    s=F[name]; gs=gray_smooth(sig)
    c=np.array([s['cx'],s['cy']])
    print(name,'offsets r-r0: '+' '.join(f'{v:5.1f}' for v in np.arange(lo,hi+1e-9,step)))
    for phi in phis:
        acc=0
        for dphi in np.linspace(-avg/2,avg/2,7):     # average over a small angular sector
            ph=phi+dphi
            d=np.array([np.cos(np.deg2rad(ph)),np.sin(np.deg2rad(ph))])
            th=np.deg2rad(s['theta_deg']); cc,ss=np.cos(th),np.sin(th)
            dx=d[0]*cc+d[1]*ss; dy=-d[0]*ss+d[1]*cc
            r0=1/np.sqrt((dx/s['a'])**2+(dy/s['b'])**2)
            rr=np.arange(lo,hi+1e-9,step)+r0
            acc=acc+sample(gs,c[None,:]+rr[:,None]*d[None,:])
        pr=acc/7
        print(f'phi={phi:5.1f}: '+' '.join(f'{v:5.1f}' for v in pr))
if __name__=='__main__':
    profiles('recess_top_edge',[20,40,60,71.5,90,110,130,150,170,200,251.5,300])

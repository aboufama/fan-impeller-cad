"""extra measurements in the straightened frame: edge blur (depth of field) along the strip, visible broad-face width,
free-end geometry. Saves p{name}_extra.npz"""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
def run(name):
    z=np.load(O+f'p{name}_trace.npz'); c=z['seed_c']; n=z['seed_n']; s=z['s']; up_s=z['up_s']
    q=np.load(O+f'p{name}_straight1_lab.npz'); SL=q['SL']; SC=q['SC']; offs=q['offs']; dn=offs[1]-offs[0]
    ns=len(s)
    # --- edge blur: 10-90 % rise distance of L across the upper edge, on profiles averaged over 6 px of station (after
    #     aligning each row on the fitted edge) -> sigma = d(10-90)/2.563
    res=[]
    for a in range(60,440,20):
        idx=np.arange(int(a*2),int((a+6)*2))
        prof=np.mean([np.interp(np.arange(-8,8.01,0.125)+up_s[i],offs,SL[i]) for i in idx],axis=0)
        x=np.arange(-8,8.01,0.125)
        lo=np.median(prof[(x>-6)&(x<-3)]); hi=np.median(prof[(x>2)&(x<4)])
        if hi-lo<12: res.append((a+3,np.nan,hi-lo)); continue
        seg=(x>-4)&(x<3); xs=x[seg]; ps=prof[seg]
        try:
            x10=xs[np.nonzero(ps>lo+0.1*(hi-lo))[0][0]]; x90=xs[np.nonzero(ps>lo+0.9*(hi-lo))[0][0]]
            res.append((a+3,(x90-x10)/2.563,hi-lo))
        except IndexError: res.append((a+3,np.nan,hi-lo))
    res=np.array(res)
    # --- visible broad face on the - side: outer limit
    Ls=ndi.gaussian_filter(SL,(4.0,1.6)); Cs=ndi.gaussian_filter(SC,(4.0,1.6))
    face=np.full(ns,np.nan)
    for i in range(ns):
        j0=np.searchsorted(offs,up_s[i]-1.5)
        if name=='11':     # face (neutral) against the tan bench: chroma crossing
            k=np.nonzero(Cs[i,:j0][::-1]>14.0)[0]
        else:              # grey face (L~75-82) against blurred white pieces (L>88): L crossing
            k=np.nonzero(Ls[i,:j0][::-1]>87.0)[0]
        if len(k): face[i]=up_s[i]-offs[j0-1-k[0]]
    np.savez(O+f'p{name}_extra.npz',blur=res,face=face)
    print(name,'edge blur sigma px by station:',' '.join(f'{int(a)}:{b:.2f}' for a,b,cn in res if np.isfinite(b)))
    print('   face width px by station:',' '.join(f'{int(a)}:{np.nanmedian(face[int(a*2):int(a*2)+20]):.1f}' for a in range(240,460,20)))
for nm in ['10','11']: run(nm)

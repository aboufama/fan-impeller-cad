import sys, json; sys.path.insert(0,'.')
import fit as F, numpy as np, fitlib as fl
from fitlib import fm
st=F.load(sys.argv[1]); p=st['params']
ab=np.array(p['meta']['marker_lines_ab']).reshape(-1,2)
# physical spacing of the marker lines measured on the model surface (mm), at x = -15, 0, 15
for x0 in (-15.0, 0.0, 15.0):
    d=[]
    for i in range(5):
        ys=np.linspace(ab[i,0]+ab[i,1]*x0, ab[i+1,0]+ab[i+1,1]*x0, 40)
        S=fm.blade_eval(p, np.full(40,x0), ys)['S']
        d.append(np.linalg.norm(np.diff(S,axis=0),axis=1).sum())
    print('surface distance between marker lines at x=%+.0f:'%x0, np.round(d,2), 'mean', round(float(np.mean(d)),2))
# model section profiles along the marker lines (hub outward = cuts 6|7 ... 1|2)
def model_profile(a,b):
    x=np.linspace(-36,34,400); y=a+b*x
    poly=np.array(fm.outline_polygon(p, 600))
    from matplotlib.path import Path
    ins=Path(poly).contains_points(np.column_stack([x,y]))
    x,y=x[ins],y[ins]
    S=fm.blade_eval(p,x,y)['S']
    c=S[-1]-S[0]; L=np.linalg.norm(c); c/=L
    # plane fit: section is nearly planar; camber = offset from chord, signed by +Z
    rel=S-S[0]; t=rel@c; perp=rel-np.outer(t,c)
    n=np.cross(c, np.cross(np.array([0,0,1.0]), c)); n/=np.linalg.norm(n)
    return t/L, (perp@n)/L, L
names=['6|7','5|6','4|5','3|4','2|3','1|2']
prof={}
for (a,b),nm in zip(ab,names):
    xi,eta,L=model_profile(a,b); prof[nm]=(xi,eta,L)
    g=np.linspace(0,1,11)
    print('model cut',nm,'chord %.1f mm'%L,'eta% (x: ccw/raised edge -> cw/low edge):',np.round(100*np.interp(g,xi,eta),1))
for ph in ['03','04','10','11','12','13','09','07','08','06']:
    d=json.load(open(f'{fl.ROOT}/work/profiles/p{ph}.json'))
    cn=np.array(d['normalised']['camber_norm']); g=np.linspace(0,1,11)
    stp=d.get('strip',{}); print('photo',ph,'strip',stp.get('most_likely') if isinstance(stp,dict) else stp,'hidden',d['trace'].get('hidden_fraction_estimate'),'eta%:',np.round(100*np.interp(g,cn[:,0],cn[:,1]),1))

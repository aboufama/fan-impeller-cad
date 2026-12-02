# fresh loading of scene data (never copied) + common helpers
import numpy as np, json
from lib import *
from rect import hom
def load_loose(ph):
    d=jl(f'{W}/scene{ph}/loose_blade.json'); c=np.array(d['contour'],float)
    if ph=='02':
        i0,i1=d['sawn_root_edge']['contour_index_range']
    else:
        i0,i1=d['root_sawn_edge']['contour_index_range']
    n=len(c)
    root=c[i0:i1+1]                       # runs from screen-right root corner to screen-left root corner
    moulded=np.r_[c[i1:],c[:i0+1]]        # from screen-left root corner clockwise over the tip to the right corner
    return dict(contour=c,root=root,moulded=moulded,cornerR=c[i0],cornerL=c[i1],raw=d)
def load_strips(ph):
    d=jl(f'{W}/scene{ph}/strips.json'); out={}
    for s in d['strips']:
        k=int(s['label']); c=np.array(s['contour'],float)
        o=dict(contour=c)
        if ph=='02':
            et=s.get('edge_tip_side'); er=s.get('edge_root_side')
            o['tip_c']=np.array(et['centreline'],float) if et else None
            o['root_c']=np.array(er['centreline'],float) if er else None
            o['tip_w']=np.array(et['white_face_limit'],float) if et and et.get('white_face_limit') else None
            o['root_w']=np.array(er['white_face_limit'],float) if er and er.get('white_face_limit') else None
            o['corners']={kk:np.array(v,float) for kk,v in s['corners'].items()}
        else:
            et=s.get('edge_tipward'); er=s.get('edge_rootward')
            o['tip_c']=np.array(et['polyline'],float) if et and 'sawn' in et.get('kind','') else None
            o['root_c']=np.array(er['polyline'],float) if er and 'sawn' in er.get('kind','') else None
            o['corners']={kk:np.array(v,float) for kk,v in s['corners'].items()}
            o['end_left']=np.array(s['end_left']['polyline'],float) if s.get('end_left') else None
            o['end_right']=np.array(s['end_right']['polyline'],float) if s.get('end_right') else None
            o['raw_tip_kind']=et.get('kind') if et else None; o['raw_root_kind']=er.get('kind') if er else None
        out[k]=o
    return out,d
def resample(p,step=1.0,closed=False):
    p=np.asarray(p,float)
    if closed: p=np.r_[p,p[:1]]
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    n=max(int(round(s[-1]/step)),2); t=np.linspace(0,s[-1],n+ (0 if closed else 1))
    if closed: t=t[:-1] if False else np.linspace(0,s[-1],n,endpoint=False)
    return np.c_[np.interp(t,s,p[:,0]),np.interp(t,s,p[:,1])]
def plen(p): return np.hypot(*np.diff(np.asarray(p,float),axis=0).T).sum()
def poly_area_centroid(p):
    x,y=p[:,0],p[:,1]; x1,y1=np.roll(x,-1),np.roll(y,-1); a=x*y1-x1*y; A=a.sum()/2
    return A, np.array([((x+x1)*a).sum(),((y+y1)*a).sum()])/(6*A)
if __name__=='__main__':
    for ph in ['02','05']:
        s,d=load_strips(ph)
        for k,o in s.items():
            print(ph,k,{kk:(None if v is None else (v.shape if hasattr(v,'shape') else str(v)[:30])) for kk,v in o.items()})
        if ph=='05':
            print(json.dumps(d['strips'][0]['edge_tipward'])[:300]); print(json.dumps(d['strips'][6]['edge_rootward'])[:200])
            print(d['bands']['12'].keys())

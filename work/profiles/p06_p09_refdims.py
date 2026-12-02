"""Strip reference dimensions (mm) read FRESH from the scene02 / scene05 metrology (never copied)."""
import json, numpy as np, os
W='/home/user/fan-cad/work/'
def _len(P):
    P=np.asarray(P,float); return float(np.hypot(*(P[-1]-P[0]))), float(np.hypot(*np.diff(P,axis=0).T).sum())
def strip_dims(label):
    out={}
    try:
        d=json.load(open(W+'scene02/strips_outline_mm.json'))['per_focal_length']
        key='1.0' if '1.0' in d else sorted(d.keys())[len(d)//2]
        g=d[key]; o={'f_over_H':key}
        for nm,k in (('tip_side',f'{label}_edge_tip_side'),('root_side',f'{label}_edge_root_side')):
            if k in g: c,a=_len(g[k]); o[nm+'_edge_chord_mm']=round(c,2); o[nm+'_edge_polyline_len_mm']=round(a,2)
        C=np.asarray(g[str(label)],float); 
        # longest extent of the outline
        from scipy.spatial.distance import pdist
        o['max_extent_mm']=round(float(pdist(C[::3]).max()),2)
        out['scene02']=o
    except Exception as e: out['scene02']={'error':repr(e)}
    try:
        d=json.load(open(W+'scene05/strips_outline_mm.json'))['strips'][str(label)]; o={}
        for nm,k in (('tip_side','edge_tipward_mm'),('root_side','edge_rootward_mm')):
            c,a=_len(d[k]); o[nm+'_edge_chord_mm']=round(c,2); o[nm+'_edge_polyline_len_mm']=round(a,2)
        from scipy.spatial.distance import pdist
        C=np.asarray(d['contour_mm'],float); o['max_extent_mm']=round(float(pdist(C[::3]).max()),2)
        out['scene05']=o
    except Exception as e: out['scene05']={'error':repr(e)}
    out['source_mtime']={f:(os.path.getmtime(W+f) if os.path.exists(W+f) else None) for f in ('scene02/strips_outline_mm.json','scene05/strips_outline_mm.json','scene02/verify_report.json','scene05/verify_report.json')}
    return out
if __name__=='__main__':
    for l in (2,4,7): print(l,json.dumps(strip_dims(l),indent=1))

"""Sawn-edge (cut) lengths in mm from the rectified strip outlines of scenes 02 and 05 (loaded fresh each run)."""
import json, numpy as np, os
W='/home/user/fan-cad/work/'
def plen(p):
    p=np.asarray(p,float); return float(np.hypot(*np.diff(p,axis=0).T).sum()), float(np.hypot(*(p[-1]-p[0])))
def cut_lengths():
    out={}
    d2=json.load(open(W+'scene02/strips_outline_mm.json'))
    d5=json.load(open(W+'scene05/strips_outline_mm.json'))
    for cut in ['12','23','34','45','56','67']:
        a,b=cut; r={}
        for f,dd in d2['per_focal_length'].items():
            r['scene02_f%s_rootside_of_%s'%(f,a)]=plen(dd[f'{a}_edge_root_side'])
        r['scene05_rootward_of_%s'%a]=plen(d5['strips'][a]['edge_rootward_mm'])
        r['scene05_tipward_of_%s'%b]=plen(d5['strips'][b]['edge_tipward_mm'])
        out[cut]=r
    mt={f:os.path.getmtime(W+f) for f in ['scene02/strips_outline_mm.json','scene05/strips_outline_mm.json','scene02/strips.json','scene05/strips.json']}
    vr={sc:os.path.exists(W+sc+'/verify_report.json') for sc in ['scene01','scene02','scene05']}
    return out,mt,vr
if __name__=='__main__':
    out,mt,vr=cut_lengths()
    for k,v in out.items():
        print(k,{kk:(round(a,1),round(b,1)) for kk,(a,b) in v.items()})
    print(mt); print(vr)

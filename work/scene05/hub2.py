import cv2, numpy as np
from lib import *
from ell import *
from hub1 import show, im, L, G
def fit_feature(e0,segs,iters=3,thr=1.0,fix=None,dt=1.0,verbose=True,final_win=None,ransac=True):
    """segs: list of (t0,t1,mode,polarity,win,min_con). returns ellipse, inlier pts, all pts, info"""
    e=np.array(e0,float)
    for it in range(iters):
        allP=[];seg_id=[]
        for k,(t0,t1,mode,pol,win,mc) in enumerate(segs):
            if it>0 and final_win is not None: win=final_win
            t=np.arange(t0,t1+1e-9,dt)
            P,c,o,v,_=trace(G,e,t,win=win,polarity=pol,mode=mode,min_con=mc)
            allP.append(P[v]); seg_id.append(np.full(v.sum(),k))
        P=np.vstack(allP); sid=np.concatenate(seg_id)
        if ransac: e,inl,d,t=ransac_fit(P,e,thr=thr,fix_ratio_theta=fix)
        else:
            e,d,t=fit_geom(P,e,fix); inl=np.abs(d)<thr
    info=dict(n_points=int(inl.sum()),rms_px=float(np.sqrt(np.mean(d[inl]**2))),arc_coverage_deg=int(coverage_deg(t[inl])),n_all=int(len(P)))
    if verbose:
        print(to_json(e),info)
        for k in range(len(segs)):
            m=(sid==k)&inl
            if m.sum(): print('   seg',k,segs[k][:3],'n',m.sum(),'/',(sid==k).sum(),'mean res',d[m].mean().round(2),'rms',np.sqrt(np.mean(d[m]**2)).round(2))
    return e,P[inl],P,dict(info,d=d,t=t,inl=inl,sid=sid)
if __name__=='__main__':
    e0=np.array([496,463,101,99.5,0.0])
    segs=[(150,330,'step',+1,(-6,6),0.5),(-30,150,'valley',0,(-5,5),1.0)]
    e,Pi,P,info=fit_feature(e0,segs,final_win=(-3,3))
    # separate fits
    ef,Pif,_,_=fit_feature(e0,segs[:1],final_win=(-3,3))
    en,Pin,_,_=fit_feature(e0,segs[1:],final_win=(-3,3))
    show('h_recess_top1.png',[Pi],[e])
    np.save('tmp_recess_top.npy',e)

import cv2, numpy as np, json, sys
from scipy import ndimage as ndi
from ell import *
im=cv2.imread('/home/user/fan-cad/photos/01.png')
g=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)

def trace(p0,tdeg,win,mode,sig=0.8,step=0.2,minstr=1.0):
    """sample along ellipse normals; return points (u,v), strength.
    mode: 'grad+' (brighter outside), 'grad-' (darker outside), 'grad' (any), 'dark' (intensity minimum), 'bright' (max)"""
    t=np.radians(np.asarray(tdeg,float))
    P=ellipse_points(p0,t); Nn=ellipse_normals(p0,t)
    offs=np.arange(-win-2,win+2+1e-6,step)
    S=P[:,None,:]+offs[None,:,None]*Nn[:,None,:]
    prof=ndi.map_coordinates(g,[S[...,1],S[...,0]],order=3,mode='nearest')
    prof=ndi.gaussian_filter1d(prof,sig/step,axis=1)
    if mode.startswith('grad'):
        q=np.gradient(prof,step,axis=1)
        if mode=='grad-': q=-q
        elif mode=='grad': q=np.abs(q)
    elif mode=='dark':
        q=ndi.gaussian_filter1d(prof,3.0/step,axis=1)-prof   # local darkness
    elif mode=='bright':
        q=prof-ndi.gaussian_filter1d(prof,3.0/step,axis=1)
    inwin=np.abs(offs)<=win
    pts=[];strg=[];tt=[]
    idx=np.nonzero(inwin)[0]
    for i in range(len(t)):
        qi=q[i]
        j=idx[np.argmax(qi[idx])]
        if j<=idx[0] or j>=idx[-1]: continue     # peak at window border -> reject
        y0,y1,y2=qi[j-1],qi[j],qi[j+1]
        if y1<minstr: continue
        den=y0-2*y1+y2
        sub=0.5*(y0-y2)/den if den<0 else 0.0
        o=offs[j]+sub*step
        pts.append(P[i]+o*Nn[i]); strg.append(y1); tt.append(tdeg[i])
    return np.array(pts).reshape(-1,2),np.array(strg),np.array(tt)

def arcs(*ranges,step=1.0):
    return np.concatenate([np.arange(a,b,step) for a,b in ranges])

def run(name,p0,tdeg,win,mode,sig=0.8,minstr=1.0,iters=3,thr=1.5,fix=None):
    p=np.array(p0,float)
    for it in range(iters):
        w=win if it==0 else max(win*0.6,2.0)
        pts,strg,tt=trace(p,tdeg,w,mode,sig=sig,minstr=minstr)
        if len(pts)<8: print(name,'too few points',len(pts)); return None
        if fix is None:
            p_new,sel,d,t=robust_fit(pts,p0=p,thr=thr)
        else:
            p_new,sel,d,t=fix(pts,p)
        p=p_new
    rms=float(np.sqrt(np.mean(d[sel]**2)))
    cov=arc_coverage(t,sel)
    print(f"{name}: c=({p[0]:.2f},{p[1]:.2f}) a={p[2]:.2f} b={p[3]:.2f} th={p[4]:.2f} b/a={p[3]/p[2]:.4f} n={sel.sum()}/{len(pts)} rms={rms:.3f} cov={cov:.0f}")
    return dict(p=p,pts=pts,sel=sel,rms=rms,cov=cov,strg=strg)

if __name__=='__main__':
    R={}
    R['recess_top_edge_near_line']=run('recess_top_edge_near_line',(478.7,588.3,94.3,81.7,0),arcs((15,165)),5,'dark',minstr=1.5)
    R['recess_floor_edge_far_line']=run('recess_floor_edge_far_line',(478.7,592,93,78,0),arcs((200,345)),4,'dark',minstr=1.5)
    R['boss_top_edge']=run('boss_top_edge',(479.4,585.8,42.2,35.8,0),arcs((0,360)),4,'grad-',minstr=0.8)
    R['boss_base']=run('boss_base',(481.1,592.2,50.6,43.9,0),arcs((0,180)),4,'grad+',minstr=0.5)
    np.save('hubtrace_tmp.npy',R,allow_pickle=True)
    # overlay
    S=5;u0,v0,u1,v1=330,450,620,770
    hp=g-cv2.GaussianBlur(g,(0,0),12)
    cb=cv2.resize(hp[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
    e=cv2.cvtColor(np.clip(128+cb*6,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)
    cols=[(0,0,255),(0,200,0),(255,0,0),(0,200,255),(255,0,255),(255,255,0)]
    for k,(name,r) in enumerate(R.items()):
        if r is None: continue
        col=cols[k%len(cols)]
        tt=np.radians(np.arange(0,360,0.5))
        E=(ellipse_points(r['p'],tt)-[u0,v0]+0.5)*S-0.5
        cv2.polylines(e,[np.round(E*16).astype(np.int32)],True,col,1,cv2.LINE_AA,shift=4)
        for q,s in zip(r['pts'],r['sel']):
            x,y=((q-[u0,v0]+0.5)*S-0.5)
            cv2.circle(e,(int(round(x)),int(round(y))),2,col if s else (128,128,128),-1)
    cv2.imwrite('hubtrace_ov.png',e)
    h=e.shape[0]
    cv2.imwrite('hubtrace_ov_top.png',e[:h//2+60]); cv2.imwrite('hubtrace_ov_bot.png',e[h//2-60:])

"""Normalisation helpers shared by p06_final.py / p09_final.py"""
import numpy as np
from scipy.interpolate import LSQUnivariateSpline

def arclen(P):
    return np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]

def normalise(P):
    """P: (N,2) image points (u,v) ordered free end -> finger end.
    Returns Q (N,2) with chord (0,0)->(1,0) and the dominant camber toward +y, plus dict (chord_px, angle, flip)."""
    P=np.asarray(P,float); a=P[0]; b=P[-1]; ch=b-a; c=np.hypot(*ch); ex=ch/c; ey=np.array([-ex[1],ex[0]])
    x=(P-a)@ex/c; y=(P-a)@ey/c
    # dominant camber = signed area
    area=np.trapezoid(y,x)
    flip = area<0
    if flip: y=-y; ey=-ey
    return np.c_[x,y], dict(chord_px=float(c),ex=ex.tolist(),ey=ey.tolist(),flipped=bool(flip),origin=a.tolist())

def shape_stats(Q,nseg=5,trim=0.04):
    """Q normalised polyline. Fit y(x) by a stiff cubic LSQ spline with nseg segments; report camber stats."""
    x=Q[:,0]; y=Q[:,1]; o=np.argsort(x); x=x[o]; y=y[o]
    xu,idx=np.unique(x,return_index=True); yu=y[idx]
    kn=np.linspace(0,1,nseg+1)[1:-1]
    sp=LSQUnivariateSpline(xu,yu,kn,k=3)
    xx=np.linspace(0,1,401); yy=sp(xx); d1=sp.derivative(1)(xx); d2=sp.derivative(2)(xx)
    i=np.argmax(yy)
    m=(xx>trim)&(xx<1-trim)
    sg=np.sign(d2[m]); xs=xx[m]
    # sign changes, ignoring tiny curvature (|y''| < 5% of max |y''|)
    thr=0.05*np.max(np.abs(d2[m])); sig=np.where(np.abs(d2[m])<thr,0,sg)
    nz=np.where(sig!=0)[0]; changes=[]
    for k in range(1,len(nz)):
        if sig[nz[k]]!=sig[nz[k-1]]: changes.append(float(0.5*(xs[nz[k]]+xs[nz[k-1]])))
    return dict(max_camber=float(yy[i]),max_camber_x=float(xx[i]),min_y=float(yy.min()),min_y_x=float(xx[np.argmin(yy)]),
                slope_free_end_deg=float(np.degrees(np.arctan(np.mean(d1[(xx>=0.0)&(xx<=0.05)])))),
                slope_finger_end_deg=float(np.degrees(np.arctan(np.mean(d1[(xx>=0.95)&(xx<=1.0)])))),
                n_curvature_sign_changes=len(changes),inflection_x=changes,
                rms_fit_resid=float(np.sqrt(np.mean((yu-sp(xu))**2)))), sp

def resample_n(Q,n=50):
    s=arclen(Q); t=np.linspace(0,s[-1],n)
    return np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])]

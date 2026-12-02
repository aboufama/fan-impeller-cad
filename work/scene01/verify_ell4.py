from verify_ell import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S=dict(sig_r=1.0,sig_phi=1.0)
def trace(mode,prange,rlo,rhi,lam=1.5,min_st=1.0,**kw):
    resp=response(mode,**kw) if mode not in('dark','bright') else response(mode)
    ph,r,st,edge=dp_path(resp,prange,rlo,rhi,lam=lam)
    keep=(~edge)&(st>min_st)
    return dict(ph=ph[keep],r=r[keep],st=st[keep],P=to_uv(ph[keep],r[keep]))
# (1) the thin dark line, all the way round in ONE dynamic-programming pass
dark=trace('dark',(0,359.5),80,96,lam=2.0,min_st=1.5)
p,d,inl,sd=fit_robust(dark['P'])
print('dark line full circle : c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f sd=%s cov=%d deg'%(*p,p[3]/p[2],inl.sum(),len(d),np.sqrt(np.mean(d[inl]**2)),np.round(sd,2),len(np.unique(np.round(dark['ph'][inl])))))
pdark=p; dark['d']=d; dark['inl']=inl
# split halves residual means
for nm,sel in (('near 0-180',dark['ph']<180),('far 180-360',dark['ph']>=180)):
    print('   ',nm,'mean resid %+.2f rms %.2f n=%d'%(d[sel&inl].mean(),np.sqrt(np.mean(d[sel&inl]**2)),(sel&inl).sum()))
# (2) outer boundary of the band (brighter outside), searched OUTSIDE the dark line: r from line+2 to line+12, far side + extremes
resp=response('grad+',**S)
# mask response inside (r <= dark r + 2)
rl=np.interp(phis_deg,dark['ph'],dark['r'],period=360)
R2=resp.copy()
for i in range(len(phis)):
    R2[i,:int((rl[i]+2.0)/DR)]=-1e3; R2[i,int((rl[i]+13)/DR):]=-1e3
ph,r,st,edge=dp_path(R2,(150,389.5),80,112,lam=1.5)
ph=ph%360
keep=(~edge)&(st>0.5)
top=dict(ph=ph[keep],r=r[keep],st=st[keep],P=to_uv(ph[keep],r[keep]))
gap=np.interp(top['ph'],phis_deg,rl)
print('outer boundary: n=%d; radial gap to dark line (normalised r px) by sector:'%len(top['ph']))
for a0 in range(150,390,20):
    s=((top['ph']-a0)%360)<20
    if s.sum(): print('   phi %3d..%3d  gap %.2f +- %.2f  strength %.2f  n=%d'%(a0%360,(a0+20)%360,(top['r'][s]-gap[s]).mean(),(top['r'][s]-gap[s]).std(),top['st'][s].mean(),s.sum()))
pt,dt,inlt,sdt=fit_robust(top['P'])
print('outer boundary free   : c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f sd=%s'%(*pt,pt[3]/pt[2],inlt.sum(),len(dt),np.sqrt(np.mean(dt[inlt]**2)),np.round(sdt,2)))
pts_,dts,inls,sds=fit_robust(top['P'],fix_shape=(pdark[3]/pdark[2],pdark[4]))
print('outer boundary [shape of dark line]: c=(%.2f,%.2f) a=%.2f b=%.2f  n=%d/%d rms=%.2f sd=%s'%(*pts_[:4],inls.sum(),len(dts),np.sqrt(np.mean(dts[inls]**2)),np.round(sds,2)))
np.save(D+'verify_ell_traces4.npy',dict(dark=dark,top=top,pdark=pdark,ptop_free=pt,ptop_shape=pts_),allow_pickle=True)
def ell_pts(p,t0=0,t1=360):
    t=np.radians(np.arange(t0,t1,0.5)); th=np.radians(p[4])
    x=p[2]*np.cos(t); y=p[3]*np.sin(t)
    return np.c_[p[0]+x*np.cos(th)-y*np.sin(th),p[1]+x*np.sin(th)+y*np.cos(th)]
big,tf=crop_up(378,495,588,690,6)
raw=big.copy()
dots(big,tf,dark['P'],(0,255,0),1.0); dots(big,tf,top['P'],(0,0,255),1.0)
fitov=raw.copy(); dots(fitov,tf,ell_pts(pdark),(0,255,0),0.8); dots(fitov,tf,ell_pts(pts_),(0,0,255),0.8)
cv2.imwrite(D+'verify_tiles/ell4_points.png',big); cv2.imwrite(D+'verify_tiles/ell4_fit.png',fitov)

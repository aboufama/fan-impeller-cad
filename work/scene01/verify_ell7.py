from verify_ell import *
from skimage import measure
T=np.load(D+'verify_ell_traces4.npy',allow_pickle=True).item(); pf=T['pdark']
TOP=np.load(D+'verify_ell_top.npy',allow_pickle=True).item()
Hj=json.load(open(D+'hub.json')); fa={f['name']:f for f in Hj['features']}
S=dict(sig_r=1.0,sig_phi=1.0)
def trace(mode,prange,rlo,rhi,lam=1.5,min_st=1.0,**kw):
    resp=response(mode,**kw) if mode not in('dark','bright') else response(mode)
    ph,r,st,edge=dp_path(resp,prange,rlo,rhi,lam=lam)
    keep=(~edge)&(st>min_st)
    return dict(ph=ph[keep],r=r[keep],st=st[keep],P=to_uv(ph[keep],r[keep]))
out={}
# boss top (full) and boss base (near half)
bt=trace('grad-',(0,359.5),33,50,**S); pbt,d,inl,sd=fit_robust(bt['P']); out['boss_top_edge']=dict(p=pbt,P=bt['P'][inl],rms=np.sqrt(np.mean(d[inl]**2)),sd=sd)
print('boss_top_edge  c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f rms=%.2f'%(*pbt,pbt[3]/pbt[2],out['boss_top_edge']['rms']))
shape=((pf[3]/pf[2]+pbt[3]/pbt[2])/2,(pf[4]+pbt[4])/2)
print('common shape (mean of floor and boss top): b/a=%.4f th=%.2f'%shape)
bb=trace('grad+',(0,180),47,64,lam=3.0,min_st=0.3,sig_r=1.5,sig_phi=2.0)
pbb,d,inl,sd=fit_robust(bb['P'],fix_shape=shape); out['boss_base']=dict(p=pbb,P=bb['P'][inl],rms=np.sqrt(np.mean(d[inl]**2)),sd=sd)
print('boss_base [common shape] c=(%.2f,%.2f) a=%.2f b=%.2f rms=%.2f sd=%s'%(*pbb[:4],out['boss_base']['rms'],np.round(sd,2)))
# far-side boss flank? look for a second edge outside the boss top on the far side (floor brighter than flank?)
bf=trace('grad+',(200,340),46,62,lam=3.0,min_st=0.3,sig_r=1.5,sig_phi=2.0)
print('far-side candidate boss-base edge: n=%d median strength %.2f (near side median %.2f)'%(len(bf['ph']),np.median(bf['st']) if len(bf['st']) else 0,np.median(bb['st'])))
# wall silhouette far: |grad| in r 122..146
g1=response('grad+',**S); g2=response('grad-',**S); R=np.maximum(g1,g2)
ph,r,st,edge=dp_path(R,(185,355),120,147,lam=2.0); keep=(~edge)&(st>1.0)
Pw=to_uv(ph[keep],r[keep]); pw,d,inl,sd=fit_robust(Pw); inlw=inl.copy(); out['wall_silhouette_far']=dict(p=pw,P=Pw[inl],rms=np.sqrt(np.mean(d[inl]**2)),sd=sd)
print('wall_silhouette_far c=(%.2f,%.2f) a=%.2f b=%.2f th=%.2f b/a=%.4f n=%d/%d rms=%.2f sd=%s'%(*pw,pw[3]/pw[2],inl.sum(),len(d),out['wall_silhouette_far']['rms'],np.round(sd,2)))
fw=fa['wall_silhouette_far']; da,_=ell_dist([fw['cx'],fw['cy'],fw['a'],fw['b'],fw['theta_deg']],Pw[inl])
print('   my wall points vs AUTHOR ellipse: mean %+.2f rms %.2f max|.| %.2f'%(da.mean(),np.sqrt(np.mean(da**2)),np.abs(da).max()))
# bore: half-level contour on 8x upsampled gray
u0,v0,u1,v1=462,568,502,604; Sx=8
g=cv2.resize(gray[v0:v1,u0:u1],None,fx=Sx,fy=Sx,interpolation=cv2.INTER_CUBIC)
g=cv2.GaussianBlur(g,(0,0),Sx*0.5)
dark_lv=np.percentile(g[(g<np.percentile(g,6))],50); bright_lv=np.median(g[:Sx*4]); lv=(dark_lv+bright_lv)/2
cs=measure.find_contours(g,lv); cmax=max(cs,key=len)
Pb=np.c_[(cmax[:,1]+0.5)/Sx-0.5+u0,(cmax[:,0]+0.5)/Sx-0.5+v0]
Pb=Pb[::4]
pb0,d0,inl0,sd0=fit_robust(Pb,fscale=0.25,fix_shape=shape)
sel=d0>-0.4
for _ in range(4):
    pb,d,inl,sd=fit_robust(Pb[sel],fscale=0.25,fix_shape=shape); dall,ang=ell_dist(pb,Pb); sel=dall>-0.4
pfree_b,dfb,_,_=fit_robust(Pb[sel],fscale=0.25)
print('bore free fit to round part: c=(%.2f,%.2f) a=%.2f b=%.2f th=%.1f'%tuple(pfree_b))
print('bore: levels dark %.0f bright %.0f; c=(%.2f,%.2f) a=%.2f b=%.2f th=%.1f rms(round part)=%.2f; flat pts=%d max depth inside=%.2f px'%(dark_lv,bright_lv,*pb,np.sqrt(np.mean(dall[sel]**2)),(~sel).sum(),-dall.min()))
fl=Pb[~sel]
if len(fl)>3:
    c=fl.mean(0); uu,ss,vv=np.linalg.svd(fl-c); dirv=vv[0]
    print('   flat chord centre (%.2f,%.2f) direction (%.2f,%.2f) length %.1f px; side relative to bore centre: du=%.2f dv=%.2f'%(*c,*dirv,np.ptp((fl-c)@dirv),c[0]-pb[0],c[1]-pb[1]))
out['bore']=dict(p=pb,P=Pb[sel],flat=fl,rms=np.sqrt(np.mean(dall[sel]**2)))
np.save(D+'verify_ell_final.npy',out,allow_pickle=True)
def ell_pts(p):
    t=np.radians(np.arange(0,360,0.5)); th=np.radians(p[4]); x=p[2]*np.cos(t); y=p[3]*np.sin(t)
    return np.c_[p[0]+x*np.cos(th)-y*np.sin(th),p[1]+x*np.sin(th)+y*np.cos(th)]
big,tf=crop_up(340,465,625,745,4); raw=big.copy()
for p,col in ((pw,(0,0,255)),(TOP['pcon'],(0,128,255)),(pf,(0,200,0)),(pbb,(255,0,255)),(pbt,(255,128,0)),(pb,(0,255,255))): dots(big,tf,ell_pts(p),col,0.7)
dots(big,tf,Pw[inlw],(0,0,128),1.0)
cv2.imwrite(D+'verify_tiles/ell7_all.png',big)
bb2,tf2=crop_up(462,568,502,604,20); r2=bb2.copy(); dots(bb2,tf2,Pb[sel],(0,255,0),1.5); dots(bb2,tf2,fl,(0,0,255),1.5); dots(bb2,tf2,ell_pts(pb),(0,255,255),0.8)
cv2.imwrite(D+'verify_tiles/ell7_bore.png',np.hstack([r2,bb2]))
bz,tf3=crop_up(420,540,545,640,8); r3=bz.copy(); dots(bz,tf3,bt['P'],(255,128,0),1.0); dots(bz,tf3,bb['P'],(255,0,255),1.0); dots(bz,tf3,ell_pts(pbb),(255,0,255),0.5); dots(bz,tf3,ell_pts(pbt),(255,128,0),0.5)
cv2.imwrite(D+'verify_tiles/ell7_boss.png',np.hstack([r3,bz]))

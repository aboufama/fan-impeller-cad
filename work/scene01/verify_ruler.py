# Independent ruler check: intensity profiles parallel to the long edges, dark-tick detection, 1-D projective fits.
from verify_common import *
from scipy import ndimage as ndi
from scipy.signal import find_peaks
from scipy.optimize import least_squares
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=json.load(open(D+'ruler.json'))
gray=cv2.cvtColor(IM,cv2.COLOR_BGR2GRAY).astype(np.float64)
# --- own edge localisation of the two long edges (gradient of gray along v at sampled columns)
def edge_v(u,v_guess,sign,win=6):
    vs=np.arange(v_guess-win,v_guess+win+0.01,0.25)
    p=ndi.map_coordinates(gray,[vs,np.full_like(vs,u)],order=3); p=ndi.gaussian_filter1d(p,3)
    g=np.gradient(p,0.25)*sign; k=np.argmax(g)
    if 0<k<len(g)-1:
        y0,y1,y2=g[k-1],g[k],g[k+1]; den=y0-2*y1+y2; sub=0.5*(y0-y2)/den if den<0 else 0
    else: sub=0
    return vs[k]+sub*0.25,g[k]
kt,ct=R['edges']['top']['v_of_u']; kb,cb=R['edges']['bottom']['v_of_u']
us=np.arange(250,780,4.0)
# sign unknown (bench vs steel brightness varies) -> use |gradient|
def edge_fit(k,c):
    vv=[];uu=[]
    for u in us:
        a=edge_v(u,k*u+c,+1); b=edge_v(u,k*u+c,-1); e=a if a[1]>b[1] else b
        if e[1]>4: vv.append(e[0]); uu.append(u)
    uu=np.array(uu); vv=np.array(vv); A=np.c_[uu,np.ones_like(uu)]
    for _ in range(3):
        sol=np.linalg.lstsq(A,vv,rcond=None)[0]; r=vv-A@sol; keep=np.abs(r)<2.5*max(0.3,1.4826*np.median(np.abs(r))); A2=A[keep]; sol=np.linalg.lstsq(A2,vv[keep],rcond=None)[0]
    return sol,np.sqrt(np.mean((vv[keep]-A2@sol)**2)),keep.sum()
(kt2,ct2),rt,nt=edge_fit(kt,ct); (kb2,cb2),rb,nb=edge_fit(kb,cb)
print('top edge   mine v=%.5f u+%.2f (rms %.2f n=%d)   author v=%.5f u+%.2f ; diff at u=250/780: %+.2f %+.2f'%(kt2,ct2,rt,nt,kt,ct,(kt2-kt)*250+ct2-ct,(kt2-kt)*780+ct2-ct))
print('bottom edge mine v=%.5f u+%.2f (rms %.2f n=%d)   author v=%.5f u+%.2f ; diff at u=250/780: %+.2f %+.2f'%(kb2,cb2,rb,nb,kb,cb,(kb2-kb)*250+cb2-cb,(kb2-kb)*780+cb2-cb))
def line_at(frac,u): return (kt2*u+ct2)*(1-frac)+(kb2*u+cb2)*frac
def profile(frac,u0=225,u1=800,half=1.5):
    u=np.arange(u0,u1,0.1); acc=0
    fr=np.arange(frac-half/72,frac+half/72+1e-9,0.5/72)
    for f in fr: acc=acc+ndi.map_coordinates(gray,[line_at(f,u),u],order=3)
    return u,acc/len(fr)
def ticks(frac,u0,u1,min_sep,prom=3.0,sig=0.6):
    u,p=profile(frac,u0,u1); ps=ndi.gaussian_filter1d(p,sig/0.1)
    bg=ndi.gaussian_filter1d(ps,min_sep*1.5/0.1)
    pk,pr=find_peaks(-(ps-bg),distance=int(min_sep*0.6/0.1),prominence=prom)
    # sub-sample: parabola
    x=[]
    for k in pk:
        y0,y1,y2=ps[k-1],ps[k],ps[k+1]; den=y0-2*y1+y2; x.append(u[k]+(0.5*(y0-y2)/den*0.1 if den>0 else 0))
    return np.array(x),pr['prominences'],(u,ps)
def proj(p,x): return (p[0]+p[1]*x)/(1+p[2]*x)
def fit_proj(x_in,u_obs,p0):
    f=lambda p:proj(p,x_in)-u_obs
    r=least_squares(f,p0,loss='soft_l1',f_scale=0.5); return r.x,f(r.x)
H=np.array(R['homography_rule_to_image']['matrix'])
def Hmap(x,frac):
    q=H@np.array([x,frac,1.0]); return q[:2]/q[2]
res={}
fig,ax=plt.subplots(4,1,figsize=(18,12))
# (a) 32nds, top edge, 0..1 in ; (b) 16ths, top edge 3..6 ; (c) 10ths bottom edge 3..6 ; (d) inch lines mid-rule
specs=[('32nds top 0-1in',0.07,236,330,3.0,1/32,0.0),('16ths top 3-6in',0.07,512,790,5.7,1/16,3.0),('10ths bottom 3-6in',0.93,512,796,9.2,1/10,3.0)]
for k,(nm,frac,u0,u1,sep,pitch,x_start) in enumerate(specs):
    x,pr,(u,ps)=ticks(frac,u0,u1,sep,prom=2.0)
    ax[k].plot(u,ps,'k',lw=0.7); ax[k].plot(x,np.interp(x,u,ps),'rv',ms=4); ax[k].set_title('%s frac=%.2f: %d ticks'%(nm,frac,len(x)),fontsize=9)
    # author's prediction for each tick value -> assign nearest
    xin_all=np.arange(x_start,6.0001,pitch) if x_start>0 else np.arange(0,1.0001,pitch)
    upred=np.array([Hmap(xi,frac)[0] for xi in xin_all])
    j=np.array([np.argmin(np.abs(upred-xx)) for xx in x]); dres=x-upred[j]
    ok=np.abs(dres)<0.45*np.median(np.diff(upred))
    # check uniqueness & completeness
    xin=xin_all[j[ok]]; uo=x[ok]
    p0=[upred[0]-x_start*0,95.0,0.007]
    p,rr=fit_proj(xin,uo,[233.0,97.0,0.007])
    inl=np.abs(rr)<1.0
    p,rr=fit_proj(xin[inl],uo[inl],p)
    res[nm]=dict(p=p,frac=frac,n=int(inl.sum()),rms=float(np.sqrt(np.mean(rr**2))))
    print('%-20s detected %d, matched %d of %d expected; my 1-D projective fit rms %.3f px; vs author homography: mean %+.3f rms %.3f px'%(nm,len(x),inl.sum(),len(xin_all),res[nm]['rms'],dres[ok].mean(),np.sqrt(np.mean(dres[ok]**2))))
    print('      my map at this frac -> u(0)=%.2f u(1)=%.2f u(3)=%.2f u(5)=%.2f u(6)=%.2f | author H: %.2f %.2f %.2f %.2f %.2f'%(*[proj(p,xx) for xx in (0,1,3,5,6)],*[Hmap(xx,frac)[0] for xx in (0,1,3,5,6)]))
    # count check: number of detected ticks strictly between consecutive inch predictions
    for a in range(int(x_start),6):
        ua,ub=Hmap(a,frac)[0],Hmap(a+1,frac)[0]; nb_=((x>ua+0.4*pitch*95)&(x<ub-0.4*pitch*95)).sum()
        if (x_start==0 and a==0) or x_start>0: print('      ticks strictly between inch %d and %d: %d (expected %d)'%(a,a+1,nb_,round(1/pitch)-1))
# (d) inch lines: long lines reach deep into the rule: profile at frac 0.30 and 0.72
for frac in (0.30,0.72):
    x,pr,(u,ps)=ticks(frac,240,790,40,prom=4.0,sig=0.8)
    ax[3].plot(u,ps+(0 if frac<0.5 else 40),lw=0.7); ax[3].plot(x,np.interp(x,u,ps)+(0 if frac<0.5 else 40),'rv',ms=4)
    pred=[Hmap(i,frac)[0] for i in range(0,7)]
    print('long dark lines at frac %.2f: %s ; author H predicts inch 0..6 at %s'%(frac,np.round(x,2),np.round(pred,2)))
plt.tight_layout(); plt.savefig(D+'verify_tiles/ruler_profiles.png',dpi=60)
# ends of the rule along the top edge (frac 0.1): step between steel and thumb/bench
u,p=profile(0.5,215,810,half=20); ps=ndi.gaussian_filter1d(p,8)
g=np.gradient(ps,0.1)
kr=np.argmax(np.abs(g)*(u>770)); print('right end of rule (mid-height) at u=%.2f ; author H(6,0.5)=%.2f'%(u[kr],Hmap(6,0.5)[0]))
# width / pitch
for x in (1,3,5):
    t=Hmap(x,0); b=Hmap(x,1); print('inch %d: rule width %.2f px ; local pitch %.2f px/in'%(x,np.hypot(*(b-t)),np.hypot(*(Hmap(x+0.5,0.5)-Hmap(x-0.5,0.5)))))
np.save(D+'verify_ruler_fits.npy',res,allow_pickle=True)

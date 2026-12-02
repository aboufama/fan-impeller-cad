from verify_ell import *
S=dict(sig_r=1.0,sig_phi=1.0)
res={}
def trace(name,mode,prange,rlo,rhi,lam=1.5,min_st=1.0,**kw):
    resp=response(mode,**kw) if mode!='dark' else response('dark')
    ph,r,st,edge=dp_path(resp,prange,rlo,rhi,lam=lam)
    keep=(~edge)&(st>min_st)
    res[name]=dict(ph=ph[keep],r=r[keep],st=st[keep],P=to_uv(ph[keep],r[keep]))
    return res[name]
trace('top_far_grad','grad+',(185,355),90,100,min_st=0.5,**S)
trace('top_near_dark','dark',(5,175),84,97)
trace('top_near_grad','grad+',(5,175),84,97,**S)
trace('floor_far_dark','dark',(185,355),78,92)
for nm,T in res.items():
    print(nm,len(T['ph']),'phi',T['ph'].min(),T['ph'].max(),'median strength',np.median(T['st']).round(2))
H_=json.load(open(D+'hub.json'))
fa={f['name']:f for f in H_['features']}
def ell_pts(f,t0=0,t1=360):
    t=np.radians(np.arange(t0,t1,0.5)); th=np.radians(f['theta_deg'])
    x=f['a']*np.cos(t); y=f['b']*np.sin(t)
    return np.c_[f['cx']+x*np.cos(th)-y*np.sin(th),f['cy']+x*np.sin(th)+y*np.cos(th)]
Z=np.load(D+'hub_edges.npz')
for nm,(u0,v0,u1,v1) in dict(farL=(385,495,485,560),farR=(480,495,580,560),left=(380,545,430,650),right=(535,545,585,650),nearL=(385,625,485,685),nearR=(480,625,580,685)).items():
    big,tf=crop_up(u0,v0,u1,v1,10)
    raw=big.copy()
    for key,col in (('top_far_grad',(0,0,255)),('top_near_dark',(0,255,255)),('top_near_grad',(0,0,255)),('floor_far_dark',(0,255,0))):
        dots(big,tf,res[key]['P'],col,1.2)
    au=raw.copy()
    dots(au,tf,Z['recess_top_edge'],(255,0,255),1.2); dots(au,tf,Z['recess_floor_edge'],(255,128,0),1.2)
    dots(au,tf,ell_pts(fa['recess_top_edge']),(0,0,255),0.7); dots(au,tf,ell_pts(fa['recess_floor_edge']),(0,255,0),0.7)
    lay=np.vstack if raw.shape[1]>raw.shape[0] else np.hstack
    cv2.imwrite(D+'verify_tiles/ell3_%s.png'%nm,lay([raw,big,au]))
np.save(D+'verify_ell_traces3.npy',res,allow_pickle=True)

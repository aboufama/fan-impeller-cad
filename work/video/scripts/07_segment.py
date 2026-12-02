# Segment the fan silhouette in selected video frames at 4x scale.
# usage: python3 07_segment.py [frame ids...]   (default: all in selection.json)
import cv2, numpy as np, json, os, sys
FR='/home/user/fan-cad/video/frames/f%04d.png'
OUT='/home/user/fan-cad/work/video'
S=4
sel=json.load(open(f'{OUT}/selection.json'))
hints=json.load(open(f'{OUT}/hints.json')) if os.path.exists(f'{OUT}/hints.json') else {}
survey=np.load(f'{OUT}/survey_masks.npy',mmap_mode='r')
ids=[int(a) for a in sys.argv[1:]] or [s['frame'] for s in sel]

def polymask(polys,shape):
    m=np.zeros(shape,np.uint8)
    for p in polys or []:
        cv2.fillPoly(m,[np.array(p,np.int32).reshape(-1,1,2)],255)
    return m
def classify(lab):
    L,a,b=lab[...,0],lab[...,1],lab[...,2]
    fan=(b<140+0.03*(L-170))&(b>121)&(L>110)&(a<137.5)
    bench=(b>141.5)&(L>50)&(a<141)
    skin=(a>140.5)&(L>80)&(b>130)
    return fan,bench,skin
def normconv(img,m,sig):
    w=cv2.GaussianBlur(m.astype(np.float32),(0,0),sig)
    out=np.empty_like(img)
    for c in range(3):
        out[...,c]=cv2.GaussianBlur(img[...,c]*m,(0,0),sig)/np.maximum(w,1e-4)
    return out,w
def local_FB(lab,m,forbid,r=11):
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    sfg=cv2.erode(m,k)>0
    sbg=(cv2.dilate(m,k)==0)&(~forbid)
    # thin parts: if erosion kills a region, fall back to a smaller erosion there
    k2=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))
    sfg2=cv2.erode(m,k2)>0
    F1,wf1=normconv(lab,sfg.astype(np.float32),14); F2,wf2=normconv(lab,sfg2.astype(np.float32),8)
    usef2=(wf2>0.05)[...,None]
    Fg=lab[sfg2].mean(0) if sfg2.any() else np.array([210,129,132],np.float32)
    F=np.where((wf1>0.02)[...,None],F1,np.where(usef2,F2,Fg))
    # prefer the tighter estimate where available (handles shaded thin blades)
    F=np.where(usef2,0.5*F+0.5*F2,F)
    B1,wb1=normconv(lab,sbg.astype(np.float32),14)
    Bg=lab[sbg].mean(0) if sbg.any() else np.array([130,134,146],np.float32)
    B=np.where((wb1>0.02)[...,None],B1,Bg)
    return F,B,sfg,sbg
def matte(lab,m,forbid,r=11):
    F,B,sfg,sbg=local_FB(lab,m,forbid,r)
    d=F-B
    # weight chroma more than lightness: shading changes L a lot, material changes b
    wts=np.array([0.6,2.0,2.0],np.float32)
    num=((lab-B)*d*wts).sum(-1); den=(d*d*wts).sum(-1)
    alpha=np.clip(num/np.maximum(den,1e-3),0,1)
    contrast=np.sqrt(den)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
    band=(cv2.dilate(m,k)>0)&(cv2.erode(m,k)==0)
    new=m.copy()
    new[band]=(alpha[band]>0.5).astype(np.uint8)*255
    new[forbid]=0
    return new,alpha,contrast,band
def keep_components(m,ref):
    n,lbl,st,_=cv2.connectedComponentsWithStats((m>0).astype(np.uint8),connectivity=8)
    out=np.zeros_like(m)
    for k in range(1,n):
        if (ref[lbl==k]>0).sum()>0.02*st[k,cv2.CC_STAT_AREA] and st[k,cv2.CC_STAT_AREA]>40: out[lbl==k]=255
    return out
def fill_holes(m,lab,bench,keep_min_area=320):
    inv=cv2.copyMakeBorder((m==0).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT,value=1)
    n,lbl,st,_=cv2.connectedComponentsWithStats(inv,connectivity=4)
    outer=lbl[0,0]
    lbl=lbl[1:-1,1:-1]; out=m.copy(); kept=0
    for k in range(1,n):
        if k==outer: continue
        reg=lbl==k
        if not reg.any(): continue
        area=int(reg.sum())
        benchfrac=float(bench[reg].mean())
        if area>=keep_min_area and benchfrac>0.5 and not FILL_ALL:
            kept+=1; continue      # real see-through gap showing the bench
        out[reg]=255
    return out,kept
def lbl_border(lbl,inv,k):
    return -1
def run(i):
    global LAST
    h=hints.get(str(i),{})
    d=f'{OUT}/v{i:04d}'; os.makedirs(d,exist_ok=True)
    im=cv2.imread(FR%i); cv2.imwrite(f'{d}/frame.png',im)
    im4=cv2.resize(im,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4); cv2.imwrite(f'{d}/frame_4x.png',im4)
    H,W=im4.shape[:2]
    lab=cv2.cvtColor(cv2.GaussianBlur(im4,(0,0),1.0),cv2.COLOR_BGR2LAB).astype(np.float32)
    fan,bench,skin=classify(lab)
    excl=polymask(h.get('exclude'),(H,W))>0
    incl=polymask(h.get('include'),(H,W))>0 if h.get('include') else np.ones((H,W),bool)
    skin=cv2.morphologyEx(skin.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))>0
    # remove tiny skin specks; keep blobs > 300 px
    n,lbl,st,_=cv2.connectedComponentsWithStats(skin.astype(np.uint8))
    skin=np.isin(lbl,[k for k in range(1,n) if st[k,cv2.CC_STAT_AREA]>300])
    if h.get('no_skin'): skin[:]=False
    forbid=excl|(~incl)|skin
    bgp=polymask(h.get('bg'),(H,W))>0
    # bench hull: convex hull of the largest tan region; the wall lies outside it
    bo=cv2.morphologyEx(bench.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9),np.uint8))
    nb,lb,sb,_=cv2.connectedComponentsWithStats(bo,connectivity=8)
    hull=np.zeros((H,W),np.uint8)
    if nb>1 and h.get('hull'):
        kb=1+int(np.argmax(sb[1:,cv2.CC_STAT_AREA]))
        pts=cv2.findNonZero((lb==kb).astype(np.uint8))
        cv2.fillConvexPoly(hull,cv2.convexHull(pts),255)
        hull=cv2.erode(hull,np.ones((int(h.get('hull_erode',9)),)*2,np.uint8))
    else:
        hull[:]=255
    c=(fan&~forbid&~bgp&(hull>0)).astype(np.uint8)*255
    c=cv2.morphologyEx(c,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    # seed: manual seeds or survey mask core
    ref=np.zeros((H,W),np.uint8)
    if h.get('seeds'):
        for (x,y) in h['seeds']: cv2.circle(ref,(int(x),int(y)),6,255,-1)
    else:
        sm=cv2.resize(np.array(survey[i]),(W,H),interpolation=cv2.INTER_NEAREST)
        ref=cv2.erode(sm,np.ones((25,25),np.uint8))*255
        if ref.sum()==0: ref=sm*255
        ref[forbid]=0
    n,lbl,st,_=cv2.connectedComponentsWithStats((c>0).astype(np.uint8),connectivity=8)
    ov=[int((ref[lbl==k]>0).sum()) for k in range(1,n)]
    m=np.zeros((H,W),np.uint8)
    if ov and max(ov)>0:
        if h.get('seeds'):
            for k in range(1,n):
                if ov[k-1]>0: m[lbl==k]=255
        else:
            m[lbl==1+int(np.argmax(ov))]=255
    # also keep fan-coloured components close to the main one (bright blade rims, far blades)
    smd=cv2.resize(np.array(survey[i]),(W,H),interpolation=cv2.INTER_NEAREST)
    if h.get('hull') or h.get('no_survey'): smd[:]=0
    if m.any():
        dist=cv2.distanceTransform(255-m,cv2.DIST_L2,5)
        for k in range(1,n):
            if st[k,cv2.CC_STAT_AREA]>60 and m[lbl==k].max()==0 and (dist[lbl==k].min()<float(h.get('near',45)) or (smd[lbl==k]>0).mean()>0.6):
                m[lbl==k]=255
    addm=polymask(h.get('add'),(H,W))
    for e in h.get('add_ellipse',[]):
        cv2.ellipse(addm,(int(e[0]),int(e[1])),(int(e[2]),int(e[3])),e[4],0,360,255,-1)
    addp=addm>0     # manual sure-foreground patches
    m[addp]=255
    m0=m.copy()
    for it in range(int(h.get('iters',8))):
        prev=m.copy()
        m,alpha,contrast,band=matte(lab,m,forbid)
        m[addp]=255
        m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
        m=keep_components(m,m0)
        if int((m!=prev).sum())<60: break
    # shaded (bench-coloured) blade parts: hand-digitised polygons, edge-snapped on lightness only
    shade_all=np.zeros((H,W),np.uint8)
    Lc=lab[...,0]
    for poly in h.get('shade',[]):
        P=polymask([poly],(H,W))
        k5=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)); k10=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17))
        core=cv2.erode(P,k5)>0
        if core.sum()<30: core=P>0
        outside=(cv2.dilate(P,k10)==0)&(m==0)
        wf=cv2.GaussianBlur(core.astype(np.float32),(0,0),9); Fl=cv2.GaussianBlur(Lc*core,(0,0),9)/np.maximum(wf,1e-4)
        wb=cv2.GaussianBlur(outside.astype(np.float32),(0,0),9); Bl=cv2.GaussianBlur(Lc*outside,(0,0),9)/np.maximum(wb,1e-4)
        dl=Fl-Bl
        al=np.clip((Lc-Bl)/np.where(np.abs(dl)<1e-3,1e-3,dl),0,1)
        band=(cv2.dilate(P,k5)>0)&(cv2.erode(P,k5)==0)&(np.abs(dl)>10)&(wf>0.02)&(wb>0.02)
        R=P.copy(); R[band]=(al[band]>0.5).astype(np.uint8)*255
        R=cv2.morphologyEx(R,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
        if not (0.6*P.sum()<R.sum()<1.4*P.sum()): R=P
        shade_all|=R
    m|=shade_all
    global FILL_ALL
    FILL_ALL=bool(h.get('fill_all_holes'))
    if h.get('seal'):
        # shaded cup interior (underside views): seal narrow inlets, fill the enclosed interior
        r=int(h['seal']); ke=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
        closed=cv2.morphologyEx(m,cv2.MORPH_CLOSE,ke)
        inv=cv2.copyMakeBorder((closed==0).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT,value=1)
        nn,ll=cv2.connectedComponents(inv,connectivity=4)
        holes=((ll!=ll[0,0])&(inv>0))[1:-1,1:-1]
        big=np.zeros_like(m); nh,lh,sh,_=cv2.connectedComponentsWithStats(holes.astype(np.uint8))
        for k in range(1,nh):
            if sh[k,cv2.CC_STAT_AREA]>400: big[lh==k]=255
        if big.any():
            m|=big
            m|=(closed&cv2.dilate(big,ke))
    m,kept=fill_holes(m,lab,bench)
    m[forbid&~addp]=0
    m=keep_components(m,m0|shade_all)
    # ---- ignore mask
    ign=np.zeros((H,W),np.uint8)
    if skin.any():
        ign[cv2.dilate(skin.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0]=255
    ign|=polymask(h.get('ignore'),(H,W))
    # low-contrast boundary (fan against white wall / fan-coloured background)
    F,B,sfg,sbg=local_FB(lab,m,forbid)
    dd=F-B; con=np.sqrt((dd*dd*np.array([0.6,2.0,2.0],np.float32)).sum(-1))
    edge=cv2.morphologyEx(m,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
    edge[:3,:]=edge[-3:,:]=False; edge[:,:3]=edge[:,-3:]=False
    low=(edge&(con<float(h.get('lowcon',22)))).astype(np.uint8)
    low=cv2.morphologyEx(cv2.dilate(low,np.ones((5,5),np.uint8)),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    # only keep runs of low-contrast boundary longer than ~12 px
    n,lbl,st,_=cv2.connectedComponentsWithStats(low)
    lowm=np.isin(lbl,[k for k in range(1,n) if st[k,cv2.CC_STAT_AREA]>90])
    autolow=cv2.dilate(lowm.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))>0
    if not h.get('no_autolow'): ign[autolow]=255
    if h.get('hull'):
        outside=(hull==0)
        nearfan=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(h.get('wall_reach',121)),)*2))>0
        wallnear=outside&nearfan&fan
        if wallnear.sum()>200:
            zone=cv2.dilate(outside.astype(np.uint8),np.ones((25,25),np.uint8))>0
            ign[zone&nearfan]=255
    # exclusion polygon borders crossing the fan are hand-drawn -> unreliable
    if excl.any():
        eb=cv2.morphologyEx(excl.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
        near=cv2.dilate(m,np.ones((9,9),np.uint8))>0
        ign[cv2.dilate((eb&near).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))>0]=255
    cv2.imwrite(f'{d}/mask_fan.png',m); cv2.imwrite(f'{d}/mask_ignore.png',ign)
    # ---- edge blur estimate: 10-90% width of alpha profile across the boundary
    _,alpha,_,_=matte(lab,m,forbid)
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    widths=[]
    dist_in=cv2.distanceTransform(m,cv2.DIST_L2,5); dist_out=cv2.distanceTransform(255-m,cv2.DIST_L2,5)
    sd=dist_out-dist_in   # signed distance, +outside
    gx=cv2.Sobel(sd,cv2.CV_32F,1,0,ksize=5); gy=cv2.Sobel(sd,cv2.CV_32F,0,1,ksize=5)
    gim=cv2.cvtColor(im4,cv2.COLOR_BGR2GRAY).astype(np.float32)
    for cnt in cs:
        pts=cnt[::12,0,:]
        for (x,y) in pts:
            if x<24 or y<24 or x>W-25 or y>H-25 or ign[y,x] or con[y,x]<35: continue
            nx,ny=gx[y,x],gy[y,x]; nn=np.hypot(nx,ny)
            if nn<1e-3: continue
            nx/=nn; ny/=nn
            t=np.arange(-20,20.5,0.5)
            xs=(x+t*nx).astype(np.float32); ys=(y+t*ny).astype(np.float32)
            prof=cv2.remap(gim,xs.reshape(1,-1),ys.reshape(1,-1),cv2.INTER_LINEAR)[0]
            a0=np.median(prof[:8]); a1=np.median(prof[-8:])
            if abs(a1-a0)<25: continue
            p=(prof-a0)/(a1-a0)
            # first crossing of 0.1 and last crossing of 0.9 around the centre
            try:
                i10=np.where(p>0.1)[0][0]; i90=np.where(p>0.9)[0][0]
                if i90>i10: widths.append((i90-i10)*0.5)
            except IndexError: pass
    blur=float(np.median(widths)) if len(widths)>8 else None
    # ---- overlay
    ov=im4.copy()
    cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(ov,cs,-1,(0,0,255),1)
    ci,_=cv2.findContours(ign,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(ov,ci,-1,(255,128,0),1)
    cv2.putText(ov,f'v{i:04d}',(8,24),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,0,0),3); cv2.putText(ov,f'v{i:04d}',(8,24),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,255),1)
    cv2.imwrite(f'{d}/overlay.png',ov)
    ys,xs=np.nonzero(m)
    touches=bool(len(xs)>0 and (xs.min()<=1 or ys.min()<=1 or xs.max()>=W-2 or ys.max()>=H-2))
    edge_len=int(edge.sum()); ign_frac=float((edge&(ign>0)).sum()/max(edge_len,1))
    auto={'frame':i,'area_px4':int((m>0).sum()),'bbox4':[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None,
          'touches_border':touches,'holes_kept':kept,'blur_px_4x':blur,'n_blur_samples':len(widths),
          'boundary_ignored_frac':ign_frac,'skin_px4':int(skin.sum())}
    auto['shade_px4']=int((shade_all>0).sum()); auto['boundary_manual_frac']=float((edge&(cv2.dilate(shade_all,np.ones((5,5),np.uint8))>0)).sum()/max(edge_len,1))
    json.dump(auto,open(f'{d}/auto.json','w'))
    return auto
if __name__=='__main__':
    for i in ids:
        a=run(i); print(a)

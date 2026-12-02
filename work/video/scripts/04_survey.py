# Per-frame survey: rough fan segmentation (native res) with temporal tracking, sharpness measures.
import cv2, numpy as np, json
FR='/home/user/fan-cad/video/frames/f%04d.png'
N=659
H,W=128,224
def classify(im):
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    L,a,b=lab[...,0],lab[...,1],lab[...,2]
    fan=(b<140+0.03*(L-170))&(b>121)&(L>110)&(a<137.5)
    bench=(b>141.5)&(L>60)&(a<141)
    skin=(a>141)&(L>90)&(b>128)
    return fan.astype(np.uint8),bench.astype(np.uint8),skin.astype(np.uint8)
def fill(m):
    ff=cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT,value=0)
    inv=(1-ff).astype(np.uint8); n2,l2=cv2.connectedComponents(inv,connectivity=4)
    ff[(l2!=l2[0,0])&(inv>0)]=1
    return ff[1:-1,1:-1]
prev=None
rows=[]
masks=np.zeros((N+1,H,W),np.uint8)
k3=np.ones((3,3),np.uint8)
for i in range(1,N+1):
    im=cv2.imread(FR%i)
    c,bench,sk=classify(im)
    c=cv2.morphologyEx(c,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
    # bench hull: convex hull of the big tan region(s)
    bo=cv2.morphologyEx(bench,cv2.MORPH_OPEN,k3)
    hull=np.zeros((H,W),np.uint8)
    pts=cv2.findNonZero(bo)
    if pts is not None and len(pts)>200:
        cv2.fillConvexPoly(hull,cv2.convexHull(pts),1)
    allowed=cv2.dilate(hull,np.ones((13,13),np.uint8))
    cc=c&allowed
    if prev is not None and prev.sum()>=30:
        cc=cc&cv2.dilate(prev,np.ones((17,17),np.uint8))
    n,lbl,stats,cent=cv2.connectedComponentsWithStats(cc,connectivity=4)
    m=np.zeros((H,W),np.uint8)
    if n>1:
        if prev is None or prev.sum()<30:
            sc=[stats[k,cv2.CC_STAT_AREA] for k in range(1,n)]
            m[lbl==1+int(np.argmax(sc))]=1
        else:
            ov=[int((lbl==k)[prev>0].sum()) for k in range(1,n)]
            keep=[k for k in range(1,n) if ov[k-1]>10 or (ov[k-1]>0 and stats[k,cv2.CC_STAT_AREA]>20)]
            for k in keep: m[lbl==k]=1
    if m.sum()<30:
        # re-acquire: largest candidate component strictly inside the bench hull
        n,lbl,stats,cent=cv2.connectedComponentsWithStats(c&hull,connectivity=4)
        if n>1:
            sc=[stats[k,cv2.CC_STAT_AREA] for k in range(1,n)]
            m[:]=0; m[lbl==1+int(np.argmax(sc))]=1
    m=fill(m)
    masks[i]=m; prev=m
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    lapim=cv2.Laplacian(g,cv2.CV_32F,ksize=3)
    area=int(m.sum())
    d={'frame':i,'lap_var_full':float(lapim.var())}
    if area>0:
        ys,xs=np.nonzero(m)
        x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())
        box=cv2.dilate(m,np.ones((7,7),np.uint8))>0
        d.update(area_px=area,cx=float(xs.mean()),cy=float(ys.mean()),bbox=[x0,y0,x1,y1],
                 lap_var_fan=float(lapim[box].var()),
                 touches_border=bool(x0<=0 or y0<=0 or x1>=W-1 or y1>=H-1),
                 border_px=int(m[0,:].sum()+m[-1,:].sum()+m[:,0].sum()+m[:,-1].sum()))
        gx=cv2.Sobel(g,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(g,cv2.CV_32F,0,1,ksize=3)/8
        gm=np.hypot(gx,gy)
        er=cv2.erode(m,k3); di=cv2.dilate(m,k3)
        band=(di>0)&(er==0)
        band[:2,:]=band[-2:,:]=False; band[:,:2]=band[:,-2:]=False
        inner=(m>0)&(cv2.erode(m,np.ones((7,7),np.uint8))>0)
        outer=(cv2.dilate(m,np.ones((9,9),np.uint8))>0)&(di==0)
        if band.sum()>10 and inner.sum()>5 and outer.sum()>5:
            contrast=abs(float(np.median(g[inner]))-float(np.median(g[outer])))+1e-3
            d['edge_grad_p75']=float(np.percentile(gm[band],75))
            d['edge_sharp']=float(np.percentile(gm[band],75)/contrast)  # ~ 1/edge width (px^-1)
        near=cv2.dilate(m,np.ones((7,7),np.uint8))
        d['skin_px']=int(sk.sum()); d['skin_near_fan_px']=int((sk&near).sum())
    else:
        d.update(area_px=0)
    # global inter-frame motion (px, native) by phase correlation -> motion blur proxy
    if i>1:
        (dx,dy),resp=cv2.phaseCorrelate(gprev,g)
        d['shift_px']=float(np.hypot(dx,dy)); d['shift_resp']=float(resp)
    gprev=g
    rows.append(d)
np.save('/home/user/fan-cad/work/video/survey_masks.npy',masks)
json.dump(rows,open('/home/user/fan-cad/work/video/survey_raw.json','w'))
cols,rws=8,7
ids=list(range(1,N+1,2))
for s in range(0,len(ids),cols*rws):
    chunk=ids[s:s+cols*rws]
    sheet=np.zeros((rws*128,cols*224,3),np.uint8)
    for k,i in enumerate(chunk):
        im=cv2.imread(FR%i)
        cs,_=cv2.findContours(masks[i],cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(im,cs,-1,(0,0,255),1)
        cv2.putText(im,str(i),(3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,0),3)
        cv2.putText(im,str(i),(3,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1)
        r,c=divmod(k,cols); sheet[r*128:(r+1)*128,c*224:(c+1)*224]=im
    cv2.imwrite(f'/home/user/fan-cad/work/video/sheets/seg_{chunk[0]:04d}_{chunk[-1]:04d}.png',sheet)

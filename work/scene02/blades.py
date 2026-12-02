import cv2, numpy as np, json
from lib import *
from mask3 import raster
im=load(); L=np.load('feat_L.npy'); H,W=L.shape
c=np.load('cont_fan_final.npy'); n=len(c)
mask=cv2.imread('mask_fan.png',0)>0
R=np.load('tmp_rings.npy',allow_pickle=True).item()
hc=np.array([R['C']['cx'],R['C']['cy']])
segs={0:(2187,166),1:(238,719),4:(1059,1588),5:(1652,2127)}
desc={0:'11:30 o\'clock (up)',1:'1:30 o\'clock (upper right)',2:'3:30 o\'clock (removed)',3:'5:30 o\'clock (removed)',4:'7:30 o\'clock (lower left)',5:'9:30 o\'clock (left)'}
def seg(i,j):
    return c[i:j+1] if i<=j else np.vstack([c[i:],c[:j+1]])
def idxs(i,j):
    return np.arange(i,j+1) if i<=j else np.r_[np.arange(i,n),np.arange(0,j+1)]
Ls=cv2.GaussianBlur(L,(0,0),2.0)
blades=[]
ridges={}
for b in range(6):
    if b in (2,3):
        blades.append(dict(index=b,position=desc[b],removed=True,note='sawn off at the root; see stub.json'))
        continue
    i,j=segs[b]; p=seg(i,j); ii=idxs(i,j)
    d=np.hypot(*(p-hc).T); k=int(np.argmax(d))
    tip=p[k]; tip_idx=int(ii[k])
    j1=c[i]; j2=c[j]
    # blade axis from junction midpoint to tip
    m=0.5*(j1+j2); ax=tip-m; Lax=np.hypot(*ax); ax/=Lax; pr=np.array([-ax[1],ax[0]])
    # cross sections: find brightest ridge
    rid=[]
    for s in np.arange(0.15,0.9,0.05)*Lax:
        o=m+ax*s
        t=np.arange(-140,140.5,0.5)
        q=o+t[:,None]*pr
        ok=(q[:,0]>1)&(q[:,0]<W-2)&(q[:,1]>1)&(q[:,1]<H-2)
        inside=np.zeros(len(t),bool); inside[ok]=bilinear(mask.astype(np.float32),q[ok])>0.99
        # contiguous run containing t=0
        z=np.where(inside)[0]
        if len(z)<30: continue
        i0=np.argmin(np.abs(t)); 
        if not inside[i0]: continue
        a=i0
        while a>0 and inside[a-1]: a-=1
        bb=i0
        while bb<len(t)-1 and inside[bb+1]: bb+=1
        a+=16; bb-=16   # 8 px margins
        if bb-a<20: continue
        v=bilinear(Ls,q[a:bb+1])
        kk=int(np.argmax(v)); prom=v[kk]-np.median(v)
        rid.append((q[a+kk,0],q[a+kk,1],prom,(t[a+kk]-t[a-16])/(t[bb+16]-t[a-16])))
    rid=np.array(rid)
    ridges[b]=rid
    width_px=None
    w=(p-m)@pr
    blades.append(dict(index=b,position=desc[b],removed=False,
        contour_index_range=[int(i),int(j)],contour_index_note='indices into contour_fan.json points, clockwise; range wraps past the end if first>last',
        tip_point=dict(u=round(float(tip[0]),2),v=round(float(tip[1]),2),contour_index=tip_idx,distance_from_hub_centre_px=round(float(d[k]),2),hub_centre_used=[round(float(hc[0]),2),round(float(hc[1]),2)]),
        junction_first=dict(u=round(float(j1[0]),2),v=round(float(j1[1]),2),contour_index=int(i)),
        junction_last=dict(u=round(float(j2[0]),2),v=round(float(j2[1]),2),contour_index=int(j)),
        axis_dir=[round(float(ax[0]),4),round(float(ax[1]),4)],length_junction_mid_to_tip_px=round(float(Lax),2),max_width_perp_axis_px=round(float(w.max()-w.min()),2)))
    print(b,'tip',tip.round(1),'d',d[k].round(1),'len',Lax.round(1),'maxw',(w.max()-w.min()).round(1))
    print('  ridge',np.round(rid,1).tolist())
np.save('blades_tmp.npy',dict(blades=blades,ridges=ridges),allow_pickle=True)
# overlay of ridges on enhanced image
g=np.clip((L-78)/(97-78),0,1); g=(g*255).astype(np.uint8); g3=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
x0,y0,x1,y1=60,90,700,660; s=2
cv=up(g3,x0,y0,x1,y1,s)
draw_poly(cv,c,x0,y0,s,(0,0,255),True,1)
for b,rid in ridges.items():
    if len(rid): 
        good=rid[rid[:,2]>=2.5]
        draw_pts(cv,rid[:,:2],x0,y0,s,(0,255,255),2)
        draw_pts(cv,good[:,:2],x0,y0,s,(0,255,0),3)
cv2.imwrite('z_blade_ridges.png',cv)

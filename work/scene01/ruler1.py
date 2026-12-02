import cv2, numpy as np
from scipy import ndimage as ndi
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; b=lab[...,2]-128
# rule = neutral grey, bench = saturated. use b channel for edges (rule b~3, bench b~30) 
bs=cv2.GaussianBlur(b,(0,0),0.8)
def edge_points(us, vlo, vhi, sign):
    pts=[]
    for u in us:
        col=bs[vlo:vhi,u]
        gr=np.gradient(col)*sign     # top edge: b decreases going down (bench->rule): sign=-1
        j=int(np.argmax(gr))
        if j<=0 or j>=len(gr)-1: continue
        y0,y1,y2=gr[j-1],gr[j],gr[j+1]; den=y0-2*y1+y2
        sub=0.5*(y0-y2)/den if den<0 else 0
        if y1>3: pts.append((u,vlo+j+sub))
    return np.array(pts)
def fitline(p,thr=0.8):
    sel=np.ones(len(p),bool)
    for _ in range(5):
        A=np.c_[p[sel,0],np.ones(sel.sum())]; k=np.linalg.lstsq(A,p[sel,1],rcond=None)[0]
        r=p[:,1]-(k[0]*p[:,0]+k[1]); s=max(1.4826*np.median(np.abs(r[sel])),0.1); sel=np.abs(r)<min(thr,3*s)
    return k,sel,r
us=np.arange(245,785)
top=edge_points(us,1008,1032,-1); bot=edge_points(us,1078,1102,+1)
kt,st,rt=fitline(top); kb,sb,rb=fitline(bot)
print('top edge: v = %.5f u + %.3f  n=%d/%d rms=%.3f'%(kt[0],kt[1],st.sum(),len(top),rt[st].std()))
print('bot edge: v = %.5f u + %.3f  n=%d/%d rms=%.3f'%(kb[0],kb[1],sb.sum(),len(bot),rb[sb].std()))
for u in (240,330,420,520,610,700,785):
    print(u,'top',kt[0]*u+kt[1],'bot',kb[0]*u+kb[1],'width',(kb[0]-kt[0])*u+kb[1]-kt[1])
np.save('ruler_edges.npy',dict(top=top,bot=bot,kt=kt,kb=kb,st=st,sb=sb),allow_pickle=True)
# quadratic check for curvature (lens distortion / non-flatness)
for nm,p,s in (('top',top,st),('bot',bot,sb)):
    q=np.polyfit(p[s,0],p[s,1],2); print(nm,'quad coeff',q, 'sag over 540px',q[0]*270**2)
# rectified strip: s along top edge direction, w across (0 = top edge, 1 = bottom edge)
S=6
uu=np.arange(225,800,1/S)
frac=np.arange(-0.08,1.08,1/(72*S))
vt=kt[0]*uu+kt[1]; vb=kb[0]*uu+kb[1]
V=vt[None,:]+frac[:,None]*(vb-vt)[None,:]; U=np.tile(uu,(len(frac),1))
strip=ndi.map_coordinates(L,[V,U],order=3)
np.save('ruler_strip.npy',strip)
e=np.clip((strip-90)*1.6,0,255).astype(np.uint8)
cv2.imwrite('ruler_strip.png',e)
print(e.shape)
w=e.shape[1]//4
for i in range(4): cv2.imwrite(f'ruler_strip_{i}.png',e[:,i*w:(i+1)*w+40])

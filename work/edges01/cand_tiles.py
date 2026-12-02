import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
import pickle
from scipy import ndimage as ndi
c = pickle.load(open(OUT+'/cands.pkl','rb'))
img = load_img(); m = load_mask(); H,W = m.shape
st = np.load(OUT+'/raw/stretch.npy')
sel = dict(dark12=[x for x in c if x['kind']=='dark' and x['scale']==1.2 and len(x['pts'])>=8 and x['strength']>=0.8],
           bright12=[x for x in c if x['kind']=='bright' and x['scale']==1.2 and len(x['pts'])>=10 and x['strength']>=1.0],
           edge10=[x for x in c if x['kind']=='edgeL' and x['scale']==1.0 and len(x['pts'])>=10 and x['strength']>=0.45],
           edge20=[x for x in c if x['kind']=='edgeL' and x['scale']==2.0 and len(x['pts'])>=14 and x['strength']>=0.25],
           dark22=[x for x in c if x['kind']=='dark' and x['scale']==2.2 and len(x['pts'])>=12 and x['strength']>=0.3],
           bright22=[x for x in c if x['kind']=='bright' and x['scale']==2.2 and len(x['pts'])>=12 and x['strength']>=0.3],
           edgeN=[x for x in c if x['kind']=='edgeN' and len(x['pts'])>=16 and x['strength']>=0.12])
occ = np.zeros((H,W),bool); kept=[]
for fam in ('dark12','bright12','edge10','edge20','dark22','bright22','edgeN'):
    dist = ndi.distance_transform_edt(~occ) if occ.any() else np.full((H,W),99.)
    new = np.zeros((H,W),bool)
    for x in sorted(sel[fam], key=lambda x:-len(x['pts'])*x['strength']):
        p = x['pts']; ix=np.clip(np.round(p[:,0]).astype(int),0,W-1); iy=np.clip(np.round(p[:,1]).astype(int),0,H-1)
        d = dist[iy,ix]
        tol = 1.6 if fam in('edge10','bright12') else 2.2
        if (d<=tol).mean()>0.6: continue
        x=dict(x); x['fam']=fam; kept.append(x); new[iy,ix]=True
    occ |= new
for i,x in enumerate(kept): x['cid']=i
print(len(kept)); 
from collections import Counter; print(Counter(x['fam'] for x in kept))
pickle.dump(kept, open(OUT+'/cands_kept.pkl','wb'))
COL = dict(dark12=(255,0,255),dark22=(200,0,140),bright12=(255,120,0),bright22=(200,160,0),edge10=(0,220,0),edge20=(0,200,200),edgeN=(0,140,255))
cnts,_ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
S=5; k=0
os.makedirs(OUT+'/cand',exist_ok=True)
for v0 in (310,475,640,805):
    for u0 in (125,300,475,650):
        w,h=190,180
        if (m[v0:v0+h,u0:u0+w]>0).mean()>=0.02:
            can = crop_up(st,u0,v0,w,h,S)
            can = (0.75*can).astype(np.uint8)
            for cc in cnts: draw_poly(can, cc[:,0,:], u0,v0,S,(255,255,255),1,True)
            for x in kept:
                p=x['pts']
                if not ((p[:,0]>u0-2)&(p[:,0]<u0+w+2)&(p[:,1]>v0-2)&(p[:,1]<v0+h+2)).any(): continue
                draw_poly(can,p,u0,v0,S,COL[x['fam']],1)
                ins = (p[:,0]>u0+3)&(p[:,0]<u0+w-8)&(p[:,1]>v0+3)&(p[:,1]<v0+h-3)
                if ins.any():
                    q = p[ins][ins.sum()//2]; qc = to_crop(q[None],u0,v0,S)[0]
                    cv2.putText(can,str(x['cid']),(int(qc[0])+3,int(qc[1])-3),cv2.FONT_HERSHEY_SIMPLEX,0.42,(0,0,0),3,cv2.LINE_AA)
                    cv2.putText(can,str(x['cid']),(int(qc[0])+3,int(qc[1])-3),cv2.FONT_HERSHEY_SIMPLEX,0.42,COL[x['fam']],1,cv2.LINE_AA)
            for uu in range((u0//50+1)*50, u0+w, 50):
                x_=int((uu-u0+0.5)*S-0.5); cv2.line(can,(x_,0),(x_,10),(0,0,255),1); cv2.putText(can,str(uu),(x_+2,22),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
            for vv in range((v0//50+1)*50, v0+h, 50):
                y_=int((vv-v0+0.5)*S-0.5); cv2.line(can,(0,y_),(10,y_),(0,0,255),1); cv2.putText(can,str(vv),(12,y_+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
            cv2.imwrite(OUT+'/cand/cand_%02d.png'%k, can)
        k+=1

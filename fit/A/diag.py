import sys, numpy as np, cv2, pickle
sys.path.insert(0,'.')
import fit as F, fitlib as fl
st=F.load(sys.argv[1]); tag=sys.argv[2]
F.weights(st)
prob=F.Problem(st,[],free_cams=False)
p=st['params']; X=prob.points(p)
for v in st['views']:
    v.update_corr(p,X); F.clean_corr(v,X)
    rA,rB=v.residuals(X)
    img=v.sc.image().copy(); S=3
    big=cv2.resize(img,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
    big=(big*0.6).astype(np.uint8)
    uv,_=fl.project(v.cam,X)
    def col(r):
        t=float(np.clip(abs(r)/3.0,0,1)); 
        return (0,int(255*(1-t)),255) if r>0 else (255,int(255*(1-t)),0)
    for i,r in zip(v.corr['iA'],rA):
        cv2.circle(big,(int(uv[i,0]*S+S/2),int(uv[i,1]*S+S/2)),3,col(r),-1)
    for q,r in zip(v.bp,rB):
        cv2.circle(big,(int(q[0]*S+S/2),int(q[1]*S+S/2)),1,col(r),-1)
    cv2.imwrite(f'diag_{tag}_{v.sid}.png',big)
    part=fl.model_parts(len(X)-12*fl.NR)
    pa=part[v.corr['iA']]; pb=part[v.corr['iB']]
    print(v.sid,'per blade |rA| mean / signed:',{int(k):(round(float(np.abs(rA[pa==k]).mean()),2),round(float(rA[pa==k].mean()),2)) for k in np.unique(pa)})
    print(v.sid,'per blade |rB| mean / signed:',{int(k):(round(float(np.abs(rB[pb==k]).mean()),2),round(float(rB[pb==k].mean()),2)) for k in np.unique(pb)})

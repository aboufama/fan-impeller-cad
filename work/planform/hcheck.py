import numpy as np, cv2
from lib import *
d=np.load('h0205.npz'); H=d['H']; p2=d['p2'].astype(float); p5=d['p5'].astype(float)
def fit_sim(A,B):
    # B ~ s R A + t
    ca=A.mean(0); cb=B.mean(0); A0=A-ca; B0=B-cb
    U,S,Vt=np.linalg.svd(A0.T@B0); D=np.diag([1,np.sign(np.linalg.det(U@Vt))])
    R=(U@D@Vt).T; s=np.trace(np.diag(S)@D)/(A0**2).sum()
    t=cb-s*R@ca
    return s,R,t
def fit_aff(A,B):
    X=np.c_[A,np.ones(len(A))]; M,_,_,_=np.linalg.lstsq(X,B,rcond=None); return M
def check(n2,f2,n5,f5,verbose=True,region=None):
    r2,u2=rectifier(n2,f2,(399.5,561.5)); r5,u5=rectifier(n5,f5,(476.5,679.5))
    A=r2(p2); B=r5(p5)
    if region is not None:
        m=region(p2); A=A[m]; B=B[m]
    s,R,t=fit_sim(A,B); res=B-(s*(R@A.T).T+t)
    M=fit_aff(A,B); sv=np.linalg.svd(M[:2].T,compute_uv=False)
    resa=B-np.c_[A,np.ones(len(A))]@M
    scale5=np.sqrt(abs(np.linalg.det(M[:2])))
    out=dict(sim_rms_rel=np.sqrt((res**2).sum(1).mean())/s/np.ptp(A,axis=0).max(), aniso=sv[0]/sv[1], aff_rms=np.sqrt((resa**2).sum(1).mean()), sim_rms=np.sqrt((res**2).sum(1).mean()))
    return out
P2=pose02('1.0'); P5=pose05()
print('n02',P2['n'],'n05',P5['n'])
for fk in ['0.7','1.0','1.4']:
    P=pose02(fk)
    for f5 in [952,1360,1904]:
        # need n05 for f5: read grid from scale.json
        g=[x for x in jl(W+'/scene05/scale.json')['grid'] if x['f_px']==f5]
        n5=np.mean([x['plusZ_in_camera'] for x in g],axis=0)
        o=check(P['n'],P['f'],n5,f5)
        # scale back to px in image 05: unit plane -> px ~ f5
        print(fk,f5,'aniso %.4f  sim_rms(px05~) %.2f  aff_rms %.2f'%(o['aniso'],o['sim_rms']*f5,o['aff_rms']*f5), 'n5',np.round(n5,4))
# lower region only (strips + loose blade)
reg=lambda p:(p[:,1]>700)
for fk in ['1.0']:
    P=pose02(fk); o=check(P['n'],P['f'],P5['n'],P5['f'],region=reg); print('lower region',o)
# homography decomposition for assumed f
for f2,f5 in [(787,952),(1124,1360),(1574,1904),(1124,1100),(1124,1700)]:
    K2=np.array([[f2,0,399.5],[0,f2,561.5],[0,0,1]]); K5=np.array([[f5,0,476.5],[0,f5,679.5],[0,0,1]])
    Hn=np.linalg.inv(K5)@H@K2
    U,S,Vt=np.linalg.svd(Hn); Hn/=S[1]
    nsol,Rs,ts,ns=cv2.decomposeHomographyMat(Hn,np.eye(3))
    print('f',f2,f5,'sv',S/S[1])
    for R,t,n in zip(Rs,ts,ns):
        n=n.ravel()
        if n[2]>0: continue
        n5=R@n
        print('   n02',np.round(n,4),'n05',np.round(n5,4),'|t|/d',np.round(np.linalg.norm(t),4), 't',np.round(t.ravel(),3))

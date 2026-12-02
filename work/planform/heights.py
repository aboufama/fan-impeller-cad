# stereo heights of the loose-blade outline from the 02/05 disparity in the common bench frame (geometry A)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from data import *
from rect import normalise, M_from_pinhole
z=np.load('rect.npz'); H=z['H']; Hi=np.linalg.inv(H)
def jac(M,p,e=1.0):
    p=np.asarray(p,float); return np.array([(hom(M,p+[e,0])-hom(M,p-[e,0]))[0]/(2*e),(hom(M,p+[0,e])-hom(M,p-[0,e]))[0]/(2*e)]).T
def camera_geometry(variant='A'):
    if variant=='A':
        n2=z['nA']; f2=1124.; pp2=(399.5,561.5); M2=z['MA']
        n5=z['Rrel']@n2; f5=1360.; pp5=(476.5,679.5)
    M5=M2@Hi
    out={}
    for nm,M,n,f,pp in [('02',M2,n2,f2,pp2),('05',M5,n5,f5,pp5)]:
        Mp=M_from_pinhole(n,f,pp); n=n/np.linalg.norm(n)
        nad=np.array([pp[0]+f*n[0]/n[2],pp[1]+f*n[1]/n[2]])
        d=np.sqrt(abs(np.linalg.det(jac(M,nad))/np.linalg.det(jac(Mp,nad))))
        out[nm]=dict(F=hom(M,nad)[0],d=d,nadir_px=nad)
    return M2,M5,out
if __name__=='__main__':
    M2,M5,G=camera_geometry('A'); print(G)
    L2=load_loose('02'); L5=load_loose('05')
    a=resample(hom(M2,L2['contour']),0.5,closed=True); b=resample(hom(M5,L5['contour']),0.25,closed=True)
    # outward normals of a
    t=np.roll(a,-3,axis=0)-np.roll(a,3,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; nrm=np.c_[t[:,1],-t[:,0]]
    A_,c=poly_area_centroid(a)
    if ((a-c)*nrm).sum(1).mean()<0: nrm=-nrm
    # signed normal distance from a to b
    tree=cKDTree(b); dd,ii=tree.query(a); sd=((b[ii]-a)*nrm).sum(1)
    # predicted normal disparity per unit height: g = (X-F5)/d5 - (X-F2)/d2
    g=(a-G['05']['F'])/G['05']['d']-(a-G['02']['F'])/G['02']['d']; gn=(g*nrm).sum(1)
    print('disparity vector per unit height (typ):',g.mean(0),' |g|',np.linalg.norm(g.mean(0)))
    h=np.where(np.abs(gn)>0.5*np.abs(gn).max(),sd/gn,np.nan)
    s=np.arange(len(a))*0.5
    np.save('loose_heights_A.npy',np.c_[a,sd,gn,h])
    fig,ax=plt.subplots(1,2,figsize=(18,8))
    sc=ax[0].scatter(a[:,0],a[:,1],c=sd,cmap='coolwarm',s=6,vmin=-3,vmax=3); plt.colorbar(sc,ax=ax[0],label='normal disparity 05-02 (px02 units)'); ax[0].set_aspect('equal'); ax[0].invert_yaxis()
    ax[0].quiver(*a.mean(0),*(g.mean(0)*30),color='k',scale=1,scale_units='xy',angles='xy'); ax[0].set_title('disparity; arrow = direction of displacement of raised points (x30 per unit h)')
    sc=ax[1].scatter(a[:,0],a[:,1],c=h/3.45,cmap='viridis',s=6,vmin=-3,vmax=12); plt.colorbar(sc,ax=ax[1],label='height above bench (mm, 3.45 px/mm), where measurable'); ax[1].set_aspect('equal'); ax[1].invert_yaxis()
    plt.tight_layout(); plt.savefig('dbg_loose_heights.png',dpi=70)
    hm=h/3.45; ok=np.isfinite(hm); print('height mm percentiles (measurable part)',np.nanpercentile(hm,[5,25,50,75,95]), 'fraction measurable',ok.mean())

from verify_ell import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
I=lin_img(); lum=I@np.array([0.0722,0.7152,0.2126])
res=json.load(open(D+'verify_ell_fits.json')); h=json.load(open(D+'hub.json')); F={f['name']:f for f in h['features']}
Ip,r,ph=polar(lum); Is=gaussian_filter1d(Ip,2.0/DPHI,axis=1,mode='wrap')
phis=[45,75,90,105,135,180,225,270,315,0]
fig,axs=plt.subplots(2,5,figsize=(20,7))
for ax,p in zip(axs.ravel(),phis):
    j=int(p/DPHI); m=(r>80)&(r<118)
    ax.plot(r[m],Is[m,j],'k')
    for nm,e,col in (('floor mine',res['recess_floor_edge'],'c'),('top mine',res['recess_top_edge'],'g'),('floor auth',F['recess_floor_edge'],'b'),('top auth',F['recess_top_edge'],'r')):
        rr=ell_radius_about(e,[np.deg2rad(p)])[0]; ax.axvline(rr,color=col,ls='--' if 'auth' in nm else '-',label=nm)
    ax.set_title('phi=%d'%p); ax.grid(alpha=0.3)
axs[0,0].legend(fontsize=7)
plt.tight_layout(); plt.savefig(D+'verify_tiles/prof_recess.png',dpi=70)

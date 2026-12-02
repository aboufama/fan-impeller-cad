import sys
from verify_common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
tag=sys.argv[1] if len(sys.argv)>1 else 'orig'
res=np.load(D+'verify_edge_%s.npy'%tag); N=len(res)
B=json.load(open(D+'blades.json'))
fig,ax=plt.subplots(4,1,figsize=(16,13))
q=N//4+1
for k in range(4):
    a=ax[k]; i=np.arange(k*q,min(N,(k+1)*q))
    a.plot(i,res[i,0],'g.',ms=3,label='half-level (lin)'); a.plot(i,res[i,1],'b.',ms=3,label='grad max (lin)')
    a.plot(i,res[i,2]*2-4,'k-',lw=0.5,label='contrast*2-4'); a.plot(i,res[i,5]*2-4,'r-',lw=0.5,label='plateau nonflat*2-4')
    a.set_ylim(-4,3); a.grid(True); a.axhline(0,color='k',lw=0.5)
    for b in B['blades']:
        for key in ('ccw_side','cw_side'):
            ci=b['junctions'][key]['contour_index']
            if i[0]<=ci<=i[-1]: a.axvline(ci,color='m'); a.text(ci,2.5,'b%d %s'%(b['index'],key[:3]),fontsize=7)
        ci=b['tip']['contour_index']
        if i[0]<=ci<=i[-1]: a.axvline(ci,color='c'); a.text(ci,2.5,'tip%d'%b['index'],fontsize=7)
    a.set_xticks(np.arange(i[0]//50*50,i[-1]+1,50))
ax[0].legend(loc='lower left',fontsize=7,ncol=4)
plt.tight_layout(); plt.savefig(D+'verify_tiles/dplot_%s.png'%tag,dpi=75)

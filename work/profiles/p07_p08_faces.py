"""Visible heights of the upper broad face (above the sawn face) and of the shadowed lower broad face (below it) along the strip."""
import sys, numpy as np
from p07_p08_lib import *
def faces(name):
    d=np.load(O+f'p{name}_pass2.npz'); c=d['c']; s=d['s']; n=d['n']; U=d['U']; T=d['T']; loC=d['loC']
    im,L,C,a,b=load(name); half=40; dn=0.25
    Ls,offs=straighten(L,c,n,half,dn); Cs,_=straighten(C,c,n,half,dn)
    Lf=gaussian_filter(Ls,(2.0,1.0)); Cf=gaussian_filter(Cs,(2.0,1.0))
    F=np.full(len(s),np.nan)
    for i in range(len(s)):
        if not np.isfinite(U[i]): continue
        j=int(round((U[i]+2+half)/dn)); jj=j
        # go up until chroma > 25 (tan / skin) or L<70 with C>18 ; white blurred background (photo 07) cannot be separated -> nan
        while jj>0 and Cf[i,jj]<25: jj-=1
        if jj>0 and Lf[i,jj]<80: F[i]=offs[jj]+(25-Cf[i,jj])/(Cf[i,jj+1]-Cf[i,jj]-1e-9)*dn
    return s,U,T,F,loC
if __name__=='__main__':
    for name in sys.argv[1:]:
        s,U,T,F,loC=faces(name)
        h=U-F; g=loC-(U+T)
        print(name,' s : top-face height h=U-F ; below-face extent g=loC-(U+T)')
        for s0 in range(20,560,20):
            m=(s>=s0-10)&(s<s0+10)
            if m.any() and np.isfinite(U[m]).any(): print('  %4d  h=%6.2f  g=%6.2f'%(s0,np.nanmedian(h[m]),np.nanmedian(g[m])))

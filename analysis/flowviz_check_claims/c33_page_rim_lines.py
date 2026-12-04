"""What do the page's own 36 'rim' lines (seeded at z=-37 mm, r = 100/105/110 mm) do?  From lines.pkl."""
import numpy as np, pickle
D=pickle.load(open('../flowviz/work/lines.pkl','rb')); DT=D['DT']; RT=0.1054
print(' r_seed | starts at (r,z) mm | ends at (r,z) mm | highest z mm at r mm | r where it passes z=-12 going up | r where it comes down through z=-39 | duration ms')
cnt=dict(gap=0,inside=0,none=0,over=0); n=0
for L in D['lines']:
    if L['kind']!='rim': continue
    P=L['P']; r=np.hypot(P[:,0],P[:,1]); z=P[:,2]; i0=int(round(-L['t0']/DT)); n+=1
    k=z.argmax(); c=np.where((z[:-1]<-0.012)&(z[1:]>=-0.012))[0]; r12=r[c[0]]*1e3 if len(c) else float('nan')
    d=np.where((z[k:-1]>-0.039)&(z[k+1:]<=-0.039))[0]; rd=r[k+d[0]]*1e3 if len(d) else float('nan')
    cnt['gap']+= (r12>=105.4); cnt['inside']+=(r12<105.4); cnt['none']+=np.isnan(r12); cnt['over']+=(z.max()>=-0.009)
    print(f" {L['r_seed']*1e3:5.0f} | ({r[0]*1e3:6.1f},{z[0]*1e3:6.1f}) | ({r[-1]*1e3:6.1f},{z[-1]*1e3:7.1f}) | {z.max()*1e3:6.1f} at {r[k]*1e3:6.1f} | {r12:6.1f} | {rd:6.1f} | {len(P)*DT*1e3:5.0f}")
print(n,'rim lines:',cnt)

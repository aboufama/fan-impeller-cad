import json, numpy as np, cv2, pickle
from verify_lib import *
from verify_ell import *
hub=json.load(open(D+'hub.json')); F={f['name']:f for f in hub['features']}
out=pickle.load(open(D+'verify_ell_out.pkl','rb'))
im=photo()
x0,y0,x1,y1=355,306,440,336; S=16
raw,_=crop_up(im,x0,y0,x1,y1,S)
g=cv2.cvtColor(raw,cv2.COLOR_BGR2GRAY).astype(np.float32)
lo,hi=np.percentile(g,2),np.percentile(g,99.5)
e=np.clip((g-lo)/(hi-lo)*255,0,255).astype(np.uint8); e=cv2.cvtColor(e,cv2.COLOR_GRAY2BGR)
ov=e.copy()
poly(ov,ell_pts(F['boss_top_edge'],2880),x0,y0,S,(0,0,255),True,1)
poly(ov,ell_pts(F['boss_base'],2880),x0,y0,S,(255,80,0),True,1)
poly(ov,ell_pts(out['boss_top_edge'][0],2880),x0,y0,S,(0,200,0),True,1)
dots(ov,out['boss_top_edge'][1],x0,y0,S,(0,220,220),r=2)
for canvas in (e,ov):
    for gx in range((x0//5+1)*5,x1,5):
        p=int((gx-x0+0.5)*S-0.5); cv2.line(canvas,(p,0),(p,6),(0,0,255),1); cv2.putText(canvas,str(gx),(p+2,14),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
    for gy in range((y0//5+1)*5,y1,5):
        p=int((gy-y0+0.5)*S-0.5); cv2.line(canvas,(0,p),(6,p),(0,0,255),1); cv2.putText(canvas,str(gy),(8,p+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
cv2.imwrite(D+'verify_tiles/bossfar.png',np.vstack([e,ov]))
# radial profiles (gray) along the far-side direction from boss top centre, for several screen angles
gs=gray_smooth(0.5)
c=np.array([F['boss_top_edge']['cx'],F['boss_top_edge']['cy']])
for phi in (200,220,240,251.5,260,280,300,320):
    d=np.array([np.cos(np.deg2rad(phi)),np.sin(np.deg2rad(phi))])
    th=np.deg2rad(F['boss_top_edge']['theta_deg']); cc,ss=np.cos(th),np.sin(th)
    dx=d[0]*cc+d[1]*ss; dy=-d[0]*ss+d[1]*cc
    r0=1/np.sqrt((dx/F['boss_top_edge']['a'])**2+(dy/F['boss_top_edge']['b'])**2)
    rr=np.arange(r0-6,r0+6.01,0.5)
    pr=sample(gs,c[None,:]+rr[:,None]*d[None,:])
    print(f'phi={phi:5.1f} r0={r0:5.1f}: '+' '.join(f'{v:5.1f}' for v in pr))
print('offsets r-r0: '+' '.join(f'{v:5.1f}' for v in np.arange(-6,6.01,0.5)))

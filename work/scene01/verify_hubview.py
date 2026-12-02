from verify_common import *
big,tf=crop_up(340,465,625,745,4)
cv2.imwrite(D+'verify_tiles/hub_raw4x.png',big)
lab=cv2.cvtColor(IM,cv2.COLOR_BGR2LAB)
L=lab[...,0]
cl=cv2.createCLAHE(clipLimit=6.0,tileGridSize=(4,4))
c=L[465:745,340:625]
e=cl.apply(c)
e=cv2.resize(e,None,fx=4,fy=4,interpolation=cv2.INTER_LANCZOS4)
cv2.imwrite(D+'verify_tiles/hub_clahe4x.png',e)
# with author's ellipses
H_=json.load(open(D+'hub.json'))
ov=big.copy()
cols=[(0,0,255),(0,128,255),(0,255,255),(0,255,0),(255,255,0),(255,0,0),(255,0,255),(128,0,255),(0,128,0)]
for f,col in zip(H_['features'],cols):
    t=np.radians(np.arange(0,360,1.0)); th=np.radians(f['theta_deg'])
    x=f['a']*np.cos(t); y=f['b']*np.sin(t)
    P=np.c_[f['cx']+x*np.cos(th)-y*np.sin(th),f['cy']+x*np.sin(th)+y*np.cos(th)]
    dots(ov,tf,P,col,0.8)
    q=tf(P[0])[0]; cv2.putText(ov,f['name'],(int(q[0])-60,int(q[1])),cv2.FONT_HERSHEY_SIMPLEX,0.4,col,1,cv2.LINE_AA)
cv2.imwrite(D+'verify_tiles/hub_author4x.png',ov)

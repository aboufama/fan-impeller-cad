import cv2, numpy as np, json
from lib import *
from hub3 import fit_con, TH, RHO
from hub2 import view
from hub4 import fit_line
c=np.load('cont_fan_final.npy')
R=np.load('tmp_rings.npy',allow_pickle=True).item()
O=np.load('tmp_outline.npy',allow_pickle=True).item()
bot=c[1003:1056]; rarc=c[786:832]
for nm,p in (('bot+rarc',np.vstack([bot,rarc])),('bot only',bot)):
    e,pp=fit_con(p,dict(cx=398,cy=395,a=120))
    print(nm,{k:round(float(v),2) for k,v in e.items()})
e_bot,pp=fit_con(np.vstack([bot,rarc]),dict(cx=398,cy=395,a=120))
right=c[746:780]
m,d,rms,r=fit_line(right); print('right line',m.round(2),d.round(4),np.rad2deg(np.arctan2(d[1],d[0])).round(2),'rms',round(rms,3))
ml,dl,rmsl,rl=fit_line(c[1592:1650])
# tangent-line check: distance of lines from e_bot / e_far
O['e_bot']=e_bot; O['bot']=bot; O['rarc']=rarc; O['right']=right; O['left']=c[1592:1650]
O['line_right']=(m,d,rms); O['line_left']=(ml,dl,rmsl)
np.save('tmp_outline.npy',O,allow_pickle=True)
im=load()
x0,y0,x1,y1=255,225,545,525; s=4
cv=up(im,x0,y0,x1,y1,s)
draw_ellipse(cv,e_bot,x0,y0,s,(0,255,0),1,n=2000)
draw_ellipse(cv,O['e_far'],x0,y0,s,(0,0,255),1,n=2000)
for (mm,dd) in ((m,d),(ml,dl)):
    draw_poly(cv,np.array([mm-dd*80,mm+dd*80]),x0,y0,s,(255,0,255),False,1)
draw_pts(cv,np.vstack([bot,rarc]),x0,y0,s,(0,255,255),1)
cv2.imwrite('z_hub_outline.png',cv)

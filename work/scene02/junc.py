import numpy as np
from lib import *
c=np.load('cont_fan_ref.npy')
c=resample_closed(c,1.0)
# orientation: make clockwise on screen (positive shoelace area in image coords = clockwise on screen)
area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
if area<0: c=c[::-1]
# start index at top-most blade tip region (min v)
i0=np.argmin(c[:,1]); c=np.roll(c,-i0,0)
np.save('cont_fan_final.npy',c)
n=len(c)
k=6
t1=c-np.roll(c,k,0); t2=np.roll(c,-k,0)-c
a1=np.arctan2(t1[:,1],t1[:,0]); a2=np.arctan2(t2[:,1],t2[:,0])
turn=np.rad2deg((a2-a1+np.pi)%(2*np.pi)-np.pi)   # positive = turning clockwise on screen (convex for cw contour)
# concave corners: strong negative turn
from scipy.signal import find_peaks
pk,_=find_peaks(-np.r_[turn,turn[:20]],height=35,distance=10)
pk=pk%n
print('n',n,'area',abs(area))
for p in sorted(set(pk)): print('concave idx',p,c[p].round(1),'turn',round(turn[p],1))
pk2,_=find_peaks(np.r_[turn,turn[:20]],height=50,distance=10)
for p in sorted(set(pk2%n)): print('convex idx',p,c[p].round(1),'turn',round(turn[p],1))

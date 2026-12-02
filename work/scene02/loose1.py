import cv2, numpy as np
from lib import *
from zoomc import zoom
im=load(); L=np.load('feat_L.npy')
def enh(x0,y0,x1,y1,lo,hi,name,s=4,gamma=1.0):
    g=np.clip((L-lo)/(hi-lo),0,1)**gamma
    g=(g*255).astype(np.uint8)
    zoom(name,x0,y0,x1,y1,s,[],img=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR),out=f'z_{name}.png',grid=10)
enh(315,765,555,1035,80,96,'loose_enh',4)
enh(60,90,700,660,78,97,'fan_enh',2)

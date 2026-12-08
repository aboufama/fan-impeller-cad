#!/usr/bin/env python3
"""Compose the two stage pictures taken by shot.js ('figure' job) into deliverables/airflow/flow_3d.png."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(HERE,'work','shots')
a=Image.open(os.path.join(S,'fig_speed.png')).convert('RGB'); b=Image.open(os.path.join(S,'fig_rim.png')).convert('RGB')
W=1500; h=int(a.height*W/a.width); a=a.resize((W,h),Image.LANCZOS); b=b.resize((W,h),Image.LANCZOS)
def font(sz,bold=False):
    for f in (['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] if bold else [])+['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f,sz)
    return ImageFont.load_default()
PAD=40; GAP=36; CAP=72; TOP=96
im=Image.new('RGB',(W+2*PAD,TOP+2*(h+CAP)+GAP),'white'); d=ImageDraw.Draw(im)      # the two pictures one above the other: readable at page width
INK=(20,24,29); INK2=(72,82,94)
d.text((PAD,30),'Air paths over the blades (other direction)',font=font(34,True),fill=INK)
for k,(img,t1) in enumerate([(a,'Speed past the blade: dark blue = slow, pale = fast (up to 23 m/s)'),
                             (b,'Paths from the rim: blue = toward the outlet, orange = back toward the inlet')]):
    y=TOP+k*(h+CAP+GAP); im.paste(img,(PAD,y))
    d.text((PAD,y+h+18),t1,font=font(26,True),fill=INK)
out=os.path.join(HERE,'..','..','deliverables','airflow','flow_3d.png'); im.save(out,optimize=True); print(out,im.size)

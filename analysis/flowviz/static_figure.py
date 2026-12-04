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
PAD=40; GAP=36; CAP=118; TOP=96
im=Image.new('RGB',(W+2*PAD,TOP+2*(h+CAP)+GAP),'white'); d=ImageDraw.Draw(im)      # the two pictures one above the other: readable at page width
INK=(20,24,29); INK2=(72,82,94)
d.text((PAD,34),'Air paths over the blades at 1250 RPM, counter-clockwise, seen while riding with the wheel',font=font(28,True),fill=INK)
for k,(img,t1,t2) in enumerate([(a,'All paths, coloured by speed past the blade (dark blue = slow, pale = fast, up to 23 m/s)','The air meets the leading edges at the top, follows the blades and leaves below.'),
                               (b,'Paths that start at the rim: blue = moving toward the outlet side, orange = moving back toward the inlet','Air from the outlet side rises around the rim, through the gap and between the blade ends, and is thrown down again.')]):
    y=TOP+k*(h+CAP+GAP); im.paste(img,(PAD,y))
    d.text((PAD,y+h+16),t1,font=font(25,True),fill=INK); d.text((PAD,y+h+54),t2,font=font(25),fill=INK2)
out=os.path.join(HERE,'..','..','deliverables','airflow','flow_3d.png'); im.save(out,optimize=True); print(out,im.size)

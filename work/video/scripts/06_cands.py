import cv2, numpy as np, json, sys
FR='/home/user/fan-cad/video/frames/f%04d.png'
r={d['frame']:d for d in json.load(open('survey_raw.json'))}
nom=[5,25,37,49,57,65,71,77,83,89,94,100,107,113,121,127,137,145,153,163,173,177,183,189,
     217,229,237,245,251,261,269,276,282,289,297,305,311,319,325,331,343,351,359,373,387,395,402,407,416,
     460,479,487,493,500,507,513,519,526,529,555,562,579,592,605,618,642,653]
picks=[]
for n in nom:
    w=[k for k in range(n-3,n+4) if k in r]
    # score: laplacian variance penalised by global shift (motion blur proxy)
    sc=[r[k]['lap_var_full']/(1+0.15*r[k].get('shift_px',0)+0.15*r.get(k+1,{}).get('shift_px',0)) for k in w]
    picks.append(w[int(np.argmax(sc))])
print(picks)
json.dump(picks,open('cand_picks.json','w'))
S=3
for s in range(0,len(picks),6):
    ch=picks[s:s+6]
    sheet=np.zeros((3*128*S,2*224*S,3),np.uint8)
    for k,i in enumerate(ch):
        im=cv2.resize(cv2.imread(FR%i),None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
        cv2.putText(im,str(i),(6,26),cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,0,0),4)
        cv2.putText(im,str(i),(6,26),cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,255,255),2)
        rr,c=divmod(k,2); sheet[rr*128*S:(rr+1)*128*S,c*224*S:(c+1)*224*S]=im
    cv2.imwrite(f'sheets/cand_{s//6:02d}.png',sheet)

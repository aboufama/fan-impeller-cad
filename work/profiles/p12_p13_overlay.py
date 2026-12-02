import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p12_p13_lib import *
BOX = {'12': (425, 585, 560, 865), '13': (415, 720, 565, 1000)}
def make(ph, z=5, tag='overlay', extra=True):
    im = cv2.imread(P+ph+'.png')
    x0, y0, x1, y1 = BOX[ph]
    c = cv2.resize(im[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_LANCZOS4)
    clean = c.copy()
    tr = np.load(OUT+f'p{ph}_trace.npz')
    def poly(pts, col, th=1, dots=False):
        q = ((pts - [x0, y0] + 0.5)*z - 0.5)
        if dots:
            for p in q[::6]: cv2.circle(c, (int(round(p[0])), int(round(p[1]))), 1, col, -1, cv2.LINE_AA)
        else:
            cv2.polylines(c, [np.round(q*16).astype(np.int32)], False, col, th, cv2.LINE_AA, shift=4)
    if extra:
        poly(tr['Tim'], (0, 255, 255), dots=True); poly(tr['Bim'], (255, 255, 0), dots=True)
    poly(tr['Uim'], (0, 0, 255)); poly(tr['Lim'], (255, 60, 0)); poly(tr['Cim'], (0, 220, 0))
    for sv in range(20, 260, 20):   # arc ticks along the centre line
        i = int(np.argmin(np.abs(tr['sg']-sv)))
        p = ((tr['Cim'][i] - [x0, y0] + 0.5)*z - 0.5)
        cv2.putText(c, str(sv), (int(p[0])-70, int(p[1])+4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    out = np.hstack([clean, c])
    cv2.putText(out, f'photo {ph}: red=convex-side edge of sawn face, green=centre line, blue=inferred back edge; dots: yellow=top silhouette, cyan=burr silhouette',
                (6, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(OUT+f'p{ph}_{tag}.png', out)
    h = out.shape[0]
    cv2.imwrite(OUT+f'p{ph}_{tag}_top.png', out[:h//2+40]); cv2.imwrite(OUT+f'p{ph}_{tag}_bot.png', out[h//2-40:])
    print(out.shape)
if __name__ == '__main__':
    for ph in ['12', '13']: make(ph)

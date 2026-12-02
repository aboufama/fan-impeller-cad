"""Final assembly for photos 10 and 11: normalisation, scale, JSON (atomic write) and overlays.
Reads the scene02 / scene05 strip metrology FRESH each time it is run."""
import sys, os, json, time; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
W2='/home/user/fan-cad/work/'
def r(x,k=2):
    if isinstance(x,(list,tuple,np.ndarray)): return [r(v,k) for v in x]
    return None if (x is None or (isinstance(x,float) and not np.isfinite(x))) else round(float(x),k)

# ------------------------------------------------------------------ reference strips (photos 02 / 05)
def strip_reference():
    out={}
    p2=W2+'scene02/strips_outline_mm.json'; p2s=W2+'scene02/strips.json'; p5=W2+'scene05/strips_outline_mm.json'
    s2=json.load(open(p2)); st2=json.load(open(p2s)); s5=json.load(open(p5))
    cuts={}
    for k in range(1,7):
        key=f'{k}_edge_root_side'; vals=[]
        for fk,d in s2['per_focal_length'].items():
            a=np.array(d[key]); vals.append(float(np.hypot(*(a[-1]-a[0]))))
        a5=np.array(s5['strips'][str(k)]['edge_rootward_mm']); c5=float(np.hypot(*(a5[-1]-a5[0])))
        cuts[f'{k}|{k+1}']=dict(photo02_chord_mm_f0p7_1p0_1p4=r(vals,1),photo05_chord_mm=r(c5,1),
                                best_mm=r(0.5*(vals[1]+c5),1),sigma_mm=r(max(0.5*abs(vals[1]-c5),0.5*(max(vals)-min(vals)),1.0),1))
    # end obliquity of each strip in photo 02: how much further the TIP-side cut reaches than the ROOT-side cut at each end
    ppm=st2['scale']['px_per_mm_from_mean_pitch']; ends={}
    for sd in st2['strips']:
        if sd['label'] in (1,): continue
        ax=np.array(sd['axis_dir']); cn=sd['corners']
        if 'tip_side_left' not in cn: continue
        L=(np.dot(cn['root_side_left'],ax)-np.dot(cn['tip_side_left'],ax))/ppm
        R=(np.dot(cn['tip_side_right'],ax)-np.dot(cn['root_side_right'],ax))/ppm
        ends[str(sd['label'])]=dict(left_end_tip_side_longer_mm=r(L,1),right_end_tip_side_longer_mm=r(R,1),
                                    length_along_axis_px=sd['extent_along_axis_px'],width_px=sd.get('width_centreline_mean_px'))
    out['cut_chord_mm']=cuts; out['strip_end_obliquity_photo02']=ends
    out['note']=('cut k|k+1 = sawn edge shared by strips k and k+1; chord = straight distance between the two ends of the cut centre line in the '
                 'bench-rectified plan view (the strips lie arched on the bench, so this is close to the section chord, not the arc). '
                 'End obliquity: positive = the tip-side cut of that strip reaches further out than its root-side cut at that end '
                 '(measured along the strip axis, photo 02, 3.55 px/mm).')
    files=[p2,p2s,p5,W2+'scene05/strips.json']
    out['source_files_mtime']={f.replace(W2,''):time.strftime('%H:%M:%S',time.localtime(os.path.getmtime(f))) for f in files}
    out['verify_report_present']={sc:os.path.exists(W2+sc+'/verify_report.json') for sc in ['scene01','scene02','scene05']}
    out['orig_backups_present']={sc:sorted(x for x in os.listdir(W2+sc) if x.endswith('.orig')) for sc in ['scene02','scene05']}
    return out

# ------------------------------------------------------------------ normalisation
def normalise(C,nsamp=51):
    """C: centre line, free end -> fingers (px). Chord (0,0)->(1,0); +y = convex side of the dominant camber."""
    p0=C[0]; p1=C[-1]; ch=p1-p0; Lc=np.linalg.norm(ch); ex=ch/Lc; ey=np.array([-ex[1],ex[0]])
    x=(C-p0)@ex/Lc; y=(C-p0)@ey/Lc
    if abs(y.min())>abs(y.max()): ey=-ey; y=-y
    assert np.all(np.diff(x)>0)
    spl=UnivariateSpline(x,y,k=5,s=len(x)*(0.25/Lc)**2)
    xx=np.linspace(0,1,1001); yy=spl(xx); d1=spl.derivative(1)(xx); d2=spl.derivative(2)(xx); kap=d2/(1+d1**2)**1.5
    xs=np.linspace(0,1,nsamp); ys=np.interp(xs,x,y); ys[0]=0.0; ys[-1]=0.0
    im=int(np.argmax(yy)); imn=int(np.argmin(yy))
    # curvature lobes: split at the zero crossings of the curvature, turning angle of each lobe = integral of d(theta);
    # lobes turning less than 3 deg are noise (a 0.3 px ripple of the edge fit over ~50 px) and are absorbed by their neighbours
    th_all=np.degrees(np.arctan(d1)); inn=np.nonzero((xx>=0.02)&(xx<=0.98))[0]
    sgn=np.sign(kap[inn]); cut=np.nonzero(np.diff(sgn)!=0)[0]+1
    lobes=[]
    for seg in np.split(inn,cut):
        if len(seg)<2: continue
        lobes.append([float(xx[seg[0]]),float(xx[seg[-1]]),float(th_all[seg[-1]]-th_all[seg[0]])])
    sig_l=[l for l in lobes if abs(l[2])>=3.0]
    merged=[]
    for l in sig_l:
        if merged and np.sign(merged[-1][2])==np.sign(l[2]): merged[-1][1]=l[1]; merged[-1][2]+=l[2]
        else: merged.append(list(l))
    infl=[]
    for a_,b_ in zip(merged[:-1],merged[1:]):
        lo,hi=a_[1],b_[0]
        if hi-lo<0.004: infl.append(0.5*(lo+hi))
        else:
            # several insignificant ripples between two real lobes: put the inflection where the slope is extreme between them
            m=(xx>=lo-0.002)&(xx<=hi+0.002); j=np.argmin(th_all[m]) if a_[2]<0 else np.argmax(th_all[m]); infl.append(float(xx[m][j]))
    turning=[round(l[2],1) for l in merged]; lobe_ranges=[[round(l[0],3),round(l[1],3)] for l in merged]
    arc=float(np.hypot(*np.diff(C,axis=0).T).sum())
    sl=lambda a,b: float(np.degrees(np.arctan(np.mean(d1[(xx>=a)&(xx<=b)]))))
    th=np.degrees(np.arctan(d1))
    return dict(chord_px=float(Lc),arc_px=arc,ex=ex,ey=ey,xs=xs,ys=ys,xx=xx,yy=yy,d1=d1,kap=kap,
                max_camber=float(yy[im]),x_max=float(xx[im]),min_camber=float(yy[imn]),x_min=float(xx[imn]),
                slope_free_end=float(th[0]),slope_free_mean=sl(0.02,0.08),slope_fing_end=float(th[-1]),slope_fing_mean=sl(0.92,0.98),
                slope_mid=float(th[500]),slope_min=float(th.min()),x_slope_min=float(xx[np.argmin(th)]),slope_max=float(th.max()),x_slope_max=float(xx[np.argmax(th)]),
                infl=infl,nchg=len(infl),turning=turning,lobe_ranges=lobe_ranges,n_raw_zero_crossings=int(len(cut)),kap_at={str(v):float(kap[int(v*1000)]) for v in (0.1,0.3,0.5,0.7,0.9)})

META={'10':dict(strip=6,strip_conf=0.6,cut='6|7',alt_cut='5|6',
        alternatives=[dict(strip=5,p=0.2,why='if the lone piece on the left of the bench is strip 7 but strip 6 is still inside the right-hand group (its labels are illegible)'),
                      dict(strip=7,p=0.08,why='if the lone short piece on the left is strip 6 rather than the root piece; contradicted by the smooth, unragged far edge of the held strip'),
                      dict(strip=4,p=0.07,why='bench piece count alone (6 on the bench) cannot exclude it')],
        evidence=['(a) bench (blurred, labels illegible): 6 pieces = 1 short piece alone on the left + a group of 5 on the right whose right-most member is the small tip cap; '
                  'the scene is seen rotated 90 deg clockwise from photo 02 (fan at right, whole blade below), so root pieces are at the left and tip pieces at the right. '
                  'The lone left piece is ~0.77x as long as the group strips (strip 7 is 0.72-0.76x of strips 4/5 in photo 02) and widens toward its lower end like strip 7 -> it is the root piece, the group is 5,4,3,2,1 and strip 6 is missing',
                  '(a2) in photo 11 the left pile has grown to two pieces (a short one + a longer one carrying a compact dark blob at 57% of its length, where the "6" sits on strip 6): the strip held here was put down there afterwards',
                  '(b) free end: the far sawn edge reaches ~23 px (~2 mm) further than the near one and the end is pointed: fits strip 6, whose tip-side cut is ~4.7 mm longer than its root-side cut at BOTH ends, with the root-side cut toward the camera',
                  '(b2) at nearly equal photo scale (finger widths) the sawn face is ~20% thicker here (21.9 px) than in photo 11 (18.3 px): this section is the more inboard of the two (the blade thickens toward the root: ~1.6 mm at the tip cap)',
                  '(c) no label visible: only a <=20 px wide sliver of one broad face is seen, near the free end'],
        bench=dict(n_pieces=6,labels_legible=[],arrangement='1 short piece alone at the left (read as strip 7), gap, group of 5 at the right (read as 5,4,3,2 and the tip cap 1 right-most); whole loose blade below, fan at the right; view rotated ~90 deg clockwise vs photo 02')),
      '11':dict(strip=5,strip_conf=0.6,cut='5|6',alt_cut='4|5',
        alternatives=[dict(strip=4,p=0.2,why='if the left-most strip of the right-hand group is 5 instead of 4 (labels are blurred smudges)'),
                      dict(strip=6,p=0.08,why='if photo 10 showed strip 5 and the order of pick-up was reversed'),
                      dict(strip=3,p=0.07,why='square free end would also fit the right end of strip 3')],
        evidence=['(a) bench (blurred): left pile of 2 pieces (a short one, read as strip 7, partly under a longer one with a compact dark label blob at 57% of its length, read as strip 6; '
                  'length ratio 0.80 vs 0.81 for 7/6 in photo 02) + right group of 3 clearly visible strips with label smudges (read as 4,3,2; the tip cap would lie behind the held strip / thumb). '
                  'One piece moved from the hand to the left pile since photo 10 -> strips are being worked through from the root side: 7 (before), 6 (photo 10), 5 (this photo)',
                  '(b) free end is cut nearly square (the two sawn edges end within ~2 px of each other): fits the left end of strip 5 (difference 0.9 mm) or strip 4 (0.0 mm), not strip 6 (4.6 mm at both ends)',
                  '(b2) sawn face ~20% thinner than in photo 10 at nearly equal photo scale: this section is further outboard than the one in photo 10',
                  '(c) no label visible on the held strip'],
        bench=dict(n_pieces='5 visible (+1 presumably hidden behind the held strip and thumb)',labels_legible=[],arrangement='left pile: short piece (7) partly under a longer piece (6); right group: 3 strips with label smudges (4,3,2) and a rounded outline at its lower right; whole loose blade below; fan at the right'))}

def build(name,ref):
    z=np.load(O+f'p{name}_trace.npz'); ex_=np.load(O+f'p{name}_extra.npz'); meta=META[name]
    bgr=cv2.imread(P+name+'.png'); H,Wd=bgr.shape[:2]
    s=z['s']; v0,v1=[float(v) for v in z['vis']]; vanish=float(z['vanish']); fit_end=float(z['fit_end'])
    i0=int(v0*2); i1=int(v1*2)
    step=4   # 2 px
    idx=np.arange(i1,i0-1,-step)                # free end -> fingers
    C=z['C'][idx]; U=z['U'][idx]; Lw=z['Lw'][idx]; t_model=z['t_model'][idx]
    Cfine=z['C'][i1:i0-1:-1]
    N=normalise(Cfine)
    t_in=float(z['t_in']); t_out=float(z['t_out']); t_mid=float(z['t_mid'])
    sig_up=float(z['sig_up']); sig_c=float(np.hypot(sig_up,0.25*(t_out-t_in)))
    # ---- scale / hidden fraction
    cut=ref['cut_chord_mm'][meta['cut']]; Lmm=cut['best_mm']; Lsig=cut['sigma_mm']
    vis_trace=N['arc_px']; partial=v0-vanish
    # strip length gripped beyond the point where the band vanishes between the finger pads: NOT measurable. Prior: a fingertip
    # pinch hides 2-9 mm. The index finger is ~125 px wide in photo 10 and ~130 px in photo 11 (+-8 px, measured between the
    # strip and the neighbouring finger), so both photos have nearly the same scale (ratio 11/10 = 1.04 +- 0.10); with equal
    # visible lengths (417 / 425 px) and cuts of 44.6 / 51.9 mm this asks for ~7 mm MORE of the strip gripped in photo 11.
    hid_mm,hid_rng={'10':(3.0,(0.5,7.0)),'11':(7.0,(3.0,12.0))}[name]
    def scale(Lm,h): return (vis_trace+partial)/(Lm-h)
    ppm=scale(Lmm,hid_mm); ppm_lo=scale(Lmm+Lsig,hid_rng[0]); ppm_hi=scale(Lmm-Lsig,hid_rng[1])
    hidden=(partial/ppm+hid_mm)/Lmm; hidden_rng=((partial/ppm_lo+hid_rng[0])/(Lmm+Lsig),(partial/ppm_hi+hid_rng[1])/(Lmm-Lsig))
    t_mm=t_mid/ppm; t_mm_lo=t_in/ppm_hi; t_mm_hi=t_out/ppm_lo
    t_sig=float(np.hypot(0.5*(t_out-t_in)/ppm, t_mid*0.5*(1/ppm_lo-1/ppm_hi)))
    alt=ref['cut_chord_mm'][meta['alt_cut']]; ppm_alt=scale(alt['best_mm'],hid_mm)
    # ---- broad face / obliquity
    face=ex_['face']; fw={int(a):float(np.nanmedian(face[int(a*2):int(a*2)+20])) for a in range(320,460,20)}
    if name=='10': fw_use={340:11.7,380:13.5,400:15.0,420:16.8,440:19.0}; fw_note='L-threshold (grey face against blurred white pieces) cross-checked on the 8x zoom; +-2 px'
    else: fw_use={k:v for k,v in fw.items() if k<=420}; fw_note='chroma threshold (white face against the tan bench); +-1.5 px; the value at the free end includes the end facet'
    fmax=max(fw_use.values()); Wpx=10.0*ppm
    alpha=float(np.degrees(np.arcsin(min(1,fmax/Wpx))))
    blur=ex_['blur']; bl=blur[np.isfinite(blur[:,1])&(blur[:,2]>25)]
    d={}
    d['photo']=name+'.png'; d['image_size_wh']=[Wd,H]
    d['strip']=dict(most_likely=meta['strip'],confidence=meta['strip_conf'],alternatives_not_excluded=meta['alternatives'],evidence=meta['evidence'],bench=meta['bench'],
                    note='Identification rests on counting and sizing BLURRED bench pieces; no label could be read in this photo. Ends are named as in photo 02 with the labels upright.')
    d['edge_facing_camera']=dict(value='root',cut=meta['cut'],confidence=0.55 if name=='10' else 0.45,
        note=('the far sawn edge is LONGER than the near one at the free end (pointed end, far corner ~23 px beyond the near corner, no end face visible); on strip 6 the tip-side cut is longer than the root-side cut at both ends, so the near edge is the root-side cut 6|7. Conditional on the strip being 6.'
              if name=='10' else
              'weak: the free end is square, which does not discriminate. Chosen because photo 10 and this photo show the same picture (same S, burr and ink on the same side, same end free), i.e. the strips were held the same way, and photo 10 shows a root-side edge; Alternative: tip-side cut 4|5 (then photo 10 would have to show a tip-side edge too, against its end shape).'))
    d['pinched_end']=dict(value='right',free_end='left',confidence=0.45 if name=='10' else 0.55,
        note=('on strip 6 both ends are oblique by the same amount (4.6 / 4.8 mm), so the end shape does not say which end is free; taken over from photo 11 (same grip). The measured obliquity (far edge ~2 mm longer) is nearer the 4.6 mm of either end than to zero.'
              if name=='10' else
              'the free end is cut square within ~2 px: on strip 5 the left end is square (tip-side cut only 0.9 mm longer) whereas at the right end the tip-side cut is 4.2 mm (~38 px) longer, which would show as a strongly pointed end. Conditional on the strip being 5 (strip 4: left end 0.0 mm, right end 2.4 mm -> same answer).'))
    d['visible_broad_face']=dict(value='back',confidence=0.45,image_side='right of the sawn face, along the last ~35% toward the free end (smooth, no burr; a thin dark line separates it from the sawn face)',
        note=('Geometrically LINKED to the two answers above: looking at a root-side edge with the RIGHT end pinched uppermost puts the labelled (+Z, marker) face on the image LEFT, so the smooth face seen on the right is the back. '
              'Rule for flipping: (root edge, right end pinched) or (tip edge, left end pinched) => labelled face on image left; the other two combinations => labelled face on image right. '
              'Independent evidence is contradictory: the marker ink and the saw burr sit together on the image-left side of the sawn face (ink where the marker was => labelled face left, supports "back"); '
              'but a saw burr normally forms on the exit side, i.e. on the unmarked back if the blade was sawn marker side up (=> labelled face right). No label or marker line is visible on the sliver itself.'))
    d['trace']=dict(order='free end -> fingers',spacing_px=2.0,n_points=len(C),
        centerline_px=r(C),upper_px=r(U),lower_px=r(Lw),thickness_px=r(t_model),
        upper_is='image-right boundary of the sawn face (crisp corner, no burr): sub-pixel maximum of the luminance/chroma gradient across the band, tracked by dynamic programming in a straightened frame, then a robust (Huber) cubic smoothing spline',
        lower_is='image-left boundary of the SOLID sawn face = upper boundary + constant body thickness along the local normal. The left side carries saw burr and marker ink, so it is not traced point by point: the thickness is the middle of a measured bracket (see thickness_bracket_px)',
        centerline_is='upper boundary + half the body thickness along the local normal (stays in the solid band, cannot be pulled by burr)',
        thickness_body_px=r(t_mid),
        thickness_bracket_px=dict(inner=r(t_in),outer=r(t_out),
            inner_is='median width of the bright white body (L within 18 units of the band white), stretches with a bench/skin background and little ink',
            outer_is='median width of all neutral (non-bench) material after removing burr teeth narrower than 8 px (grey opening along the strip); still contains the base of the burr',
            inked_stretch_outer_px=r(float(np.nanmedian((z['Cop']-z['up_s'])[np.isfinite(z['Cop'])&(s>(135 if name=="10" else 196))&(s<(205 if name=="10" else 258))])),1),
            thickness_trend_px_per_100px=r(float(z['slope'])*100,2),thickness_trend_sigma=r(float(z['slope_sd'])*100,2),trend_used=bool(z['use_lin'])),
        centerline_sigma_px=dict(typical=r(sig_c),note='upper edge scatter %.2f px (robust) combined with a quarter of the thickness bracket; a wrong body thickness shifts the whole line sideways by half the error (parallel offset), which changes the normalised camber by < 0.002'%sig_up,
            **({'bridged_stretch':1.5,'bridged_stretch_from_free_end_px':[r(v1-250,0),r(v1-166,0)],'bridged_note':'84 px of upper edge (166-250 px from the point where the band leaves the fingers) lie against a blurred WHITE bench strip with no usable contrast: the curve there is held by 4 low-weight anchors read from averaged L profiles (+-1.2 px) and by the reliable data on both sides; a further 30 px (288-318) are bridged by the spline'} if name=='10' else {})),
        extrapolated_px_at_free_end=r(v1-fit_end,0),
        extrapolated_note='the last %d px before the free end continue the upper-edge spline with its end slope and the mean curvature of its last 60 px: the detected edge there is the oblique END edge of the sawn face (the section tapers on the image-right side over its last ~18 px), not its side'%int(v1-fit_end),
        free_end_px=r(C[0]),last_fully_visible_point_px=r(C[-1]),band_vanishes_between_fingers_px=r(z['C'][int(vanish*2)]),
        partially_visible_extra_length_px=r(partial,1),
        free_end_is='middle of the END edge of the rough sawn face, which runs obliquely across the band over ~18 px of strip length (+-4 px along the strip)',
        visible_arc_px=r(N['arc_px'],1),
        hidden_fraction_estimate=r(hidden,2),hidden_fraction_range=r(hidden_rng,2),
        hidden_fraction_note=('fraction of the %.1f mm long cut %s that is NOT covered by the trace: %d px of band partly covered by the finger pads plus an assumed %.0f mm (%.0f-%.0f mm) gripped beyond the point where the band disappears. '
                              'There is no independent scale in this photo: the grip depth is a judgement (fingertip pinch, and the finger-size comparison between photos 10 and 11 in scale.finger_scale_check), not a measurement.')%(Lmm,meta['cut'],int(partial),hid_mm,hid_rng[0],hid_rng[1]))
    d['perspective']=dict(view_quality=0.7 if name=='10' else 0.8,
        broad_face_visible=True,broad_face_side='image right (the +y / convex side of the free-end hump)',
        broad_face_width_px_at_distance_from_free_end={str(int(v1-k)):r(v,1) for k,v in sorted(fw_use.items())},
        broad_face_width_note=fw_note+'; zero beyond ~%d px from the free end'%int(v1-300),
        obliquity_deg=r(alpha,1),obliquity_deg_range=[r(alpha*0.7,1),r(alpha*1.35,1)],
        obliquity_note=('rotation of the view about the chord (long) axis toward the image-right broad face at the free end: visible face width %.0f px over a strip width of 10 mm ~ %.0f px. It falls to zero ~%d px from the free end and presumably changes sign toward the fingers (the far edge is hidden behind the burr there): '
                        'the two sawn edges of the strip are not parallel curves (blade twist + camber change over 10 mm of radius), so no single view is edge-on everywhere.')%(fmax,Wpx,int(v1-300)),
        effect_on_camber=('Only the NEAR sawn edge is traced, a (nearly) plane curve. A rotation about the chord axis foreshortens camber heights by cos(obliquity) (%.1f%% at %.0f deg); a rotation about the thickness axis foreshortens the chord and inflates camber/chord by 1/cos. '
                          'A projective view of a plane curve cannot create or remove an inflection, so the S shape is real. At close range the image scale also varies along the strip if one end is nearer the camera: normalised x positions uncertain by ~0.02, amplitudes by ~8%% (not corrected).')%(100*(1-np.cos(np.radians(alpha))),alpha),
        yaw_evidence=('free end: no end face visible, far corner displaced ~23 px along the strip -> real planform obliquity of the end, yaw about the thickness axis <= ~0' if name=='10' else
                      'free end: a small speckled facet (~18 px) is visible beyond the end of the sawn face -> the free end points slightly toward the camera (yaw about the thickness axis ~5-12 deg) or the end corner is chamfered/torn'),
        camber_amplitude_relative_uncertainty=0.08,normalised_x_uncertainty=0.02,
        edge_blur_sigma_px=dict(median=r(float(np.median(bl[:,1])),2),min=r(float(bl[:,1].min()),2),max=r(float(bl[:,1].max()),2),stations_from_fingers_px=r(bl[:,0],0),values=r(bl[:,1],2)),
        depth_of_field='strip sharp from the fingers to the free end (edge blur sigma %.1f px, no trend along the strip); bench pieces behind are defocused (blur ~8-10 px), which is why their labels are illegible'%float(np.median(bl[:,1])))
    side='image right'
    d['normalised']=dict(definition='visible chord: free end (0,0) -> last fully visible point at the fingers (1,0); +y = convex side of the dominant camber (the hump near the free end)',
        plus_y_is_image_side=side+' (the side of the crisp edge and of the visible smooth broad face; burr and ink are on the -y side)',
        chord_px=r(N['chord_px'],2),arc_px=r(N['arc_px'],1),
        camber_norm=[[round(float(a),4),round(float(b),5)] for a,b in zip(N['xs'],N['ys'])],
        max_camber=r(N['max_camber'],4),x_max_camber=r(N['x_max'],3),reflex_camber=r(N['min_camber'],4),x_reflex_camber=r(N['x_min'],3),
        max_camber_sigma=r(max(0.08*N['max_camber'],sig_c/N['chord_px']),4),
        end_slope_free_deg=r(N['slope_free_mean'],2),end_slope_fingers_deg=r(N['slope_fing_mean'],2),
        end_slope_note='means over x = 0.02..0.08 and 0.92..0.98 (robust); the tangent exactly at the end points is given below but depends on the spline end condition (+-5 deg); the last %d px at the free end are a continuation, not data'%int(v1-fit_end),
        end_slope_free_deg_at_x0=r(N['slope_free_end'],2),end_slope_fingers_deg_at_x1=r(N['slope_fing_end'],2),
        end_slope_free_deg_mean_x002_008=r(N['slope_free_mean'],2),end_slope_fingers_deg_mean_x092_098=r(N['slope_fing_mean'],2),
        mid_slope_deg=r(N['slope_mid'],2),steepest_negative_slope_deg=r(N['slope_min'],2),x_steepest_negative_slope=r(N['x_slope_min'],3),
        slope_convention='angle of the camber-line tangent to the visible chord, atan(dy/dx) in the normalised frame, x from the free end toward the fingers',
        n_curvature_sign_changes=N['nchg'],inflection_x=r(N['infl'],3),turning_angles_deg=N['turning'],turning_lobe_x_ranges=N['lobe_ranges'],
        curvature_note='sign changes counted between curvature lobes that turn the tangent by >= 3 deg; %d raw zero crossings of the fitted curvature in 0.02..0.98 (ripples of the edge spline below that level are ignored)'%N['n_raw_zero_crossings'],
        curvature_norm_at_x={k:r(v,3) for k,v in N['kap_at'].items()},
        shape_class=('S-shaped (reflexed): one inflection' if N['nchg']==1 else ('C-shaped' if N['nchg']==0 else 'multiple inflections (%d)'%N['nchg'])),
        plus_y_dir_image_uv=r(N['ey'],4),chord_dir_image_uv=r(N['ex'],4),
        thickness_over_visible_chord=r(t_mid/N['chord_px'],4),thickness_over_visible_chord_range=[r(t_in/N['chord_px'],4),r(t_out/N['chord_px'],4)],
        hidden_part_note='the chord is the VISIBLE chord only; about %.0f%% of the strip continues into the fingers beyond x=1, so full-chord camber values and positions differ accordingly'%(100*hidden))
    d['scale']=dict(px_per_mm_estimate=r(ppm,2),px_per_mm_range=[r(ppm_lo,2),r(ppm_hi,2)],
        blade_thickness_mm=r(t_mm,2),blade_thickness_mm_sigma=r(t_sig,2),blade_thickness_mm_range=[r(t_mm_lo,2),r(t_mm_hi,2)],
        visible_chord_mm=r(N['chord_px']/ppm,1),max_camber_mm=r(N['max_camber']*N['chord_px']/ppm,2),reflex_camber_mm=r(N['min_camber']*N['chord_px']/ppm,2),
        note=('thickness = %.1f px body / scale; scale = (traced arc %.0f px + %d px partly hidden) / (cut %s length %.1f mm - %.0f mm gripped). '
              'If the edge were the other cut of this strip (%s, %.1f mm) the scale would be %.2f px/mm and the thickness %.2f mm. A saw cut not square to the surface would inflate the value.')
              %(t_mid,vis_trace,int(partial),meta['cut'],Lmm,hid_mm,meta['alt_cut'],alt['best_mm'],ppm_alt,t_mid/ppm_alt),
        finger_scale_check=dict(index_finger_visible_width_px={'photo10':125,'photo11':130},sigma_px=8,scale_ratio_photo11_over_photo10=1.04,scale_ratio_sigma=0.10,
            this_solution_ratio=None,
            note='hand read from 2.5x crops (p10_hand.png, p11_hand.png): the two photos were taken at nearly the same scale. An index finger seen from the side is 12-14 mm thick -> 9-10.8 px/mm, consistent with the estimate. '
                 'With equal scale the sawn face is ~20% thicker in photo 10 (21.9 px) than in photo 11 (18.3 px): the photo-10 section is the thicker, i.e. presumably the more inboard one (the tip cap measures ~1.6 mm in p04.json).'),
        handwriting_11mm_note=('nothing measured here is 11 mm or 1.1 mm: section thickness ~%.1f mm (a 1.1 mm blade would need a scale of %.0f px/mm, i.e. a visible length of only %.0f mm of a %.0f mm cut), '
                               'camber hump ~%.1f mm, reflex ~%.1f mm, strip width 10 mm.')%(t_mm,t_mid/1.1,N['chord_px']/(t_mid/1.1),Lmm,N['max_camber']*N['chord_px']/ppm,abs(N['min_camber'])*N['chord_px']/ppm))
    d['strip_reference']=ref
    d['overlay']=f'p{name}_overlay.png'
    d['overlay_legend']='red = upper (crisp) boundary, blue = lower boundary of the solid body, green = centre line (yellow-green dashes near the fingers = partly hidden stretch, not in the trace); yellow ticks = arc length from the band vanishing point in px; 4x zoom of the photo crop, red rulers in full-resolution px'
    d['handedness_invariant']=dict(statement=('Whatever the identification of ends and faces: seen with the strip hanging from the fingers, the camber line is an S. Its larger hump lies in the half near the FREE end and bulges toward the image-right side, '
        'which is the side of the crisp burr-free edge and of the broad face that becomes visible near the free end; saw burr and marker ink are on the hollow (image-left) side of that hump. The smaller, opposite lobe lies near the fingers.'),
        hump_free_end_mm=r(N['max_camber']*N['chord_px']/ppm,2),lobe_finger_end_mm=r(abs(N['min_camber'])*N['chord_px']/ppm,2),visible_chord_mm=r(N['chord_px']/ppm,1),mm_values_scale_uncertainty_rel=0.12)
    d['scripts']=['p10_p11_lib.py','p10_p11_crops.py','p10_p11_straight1.py','p10_p11_prof1.py','p10_p11_edges1.py','p10_p11_trace.py','p10_p11_measure_extra.py','p10_p11_overlay.py','p10_p11_report.py']
    return d,N

def main():
    ref=strip_reference()
    D={};NN={}
    for nm in ['10','11']: D[nm],NN[nm]=build(nm,ref)
    rat=round(D['11']['scale']['px_per_mm_estimate']/D['10']['scale']['px_per_mm_estimate'],3)
    for nm in ['10','11']: D[nm]['scale']['finger_scale_check']['this_solution_ratio']=rat
    # ---- comparison of the two normalised traces
    a=np.array(D['10']['normalised']['camber_norm']); b=np.array(D['11']['normalised']['camber_norm'])
    dif=a[:,1]-b[:,1]; rms=float(np.sqrt(np.mean(dif**2)))
    # 180-deg rotated pairing (the other strip held by the opposite end): y'(x) = -y(1-x); then dominant-sign rule would flip it back -> compare shapes y(1-x) with sign chosen for best match
    brev=b[::-1,1]; rms_rev=min(float(np.sqrt(np.mean((a[:,1]-brev)**2))),float(np.sqrt(np.mean((a[:,1]+brev)**2))))
    comp=dict(same_strip=False,same_strip_note='different strips (bench arrangement changed between the photos; free ends differ: pointed in 10, square in 11): read as neighbouring strips 6 and 5, held the same way',
              rms_diff_norm=round(rms,4),max_abs_diff_norm=round(float(np.abs(dif).max()),4),rms_diff_norm_if_one_trace_reversed=round(rms_rev,4),
              max_camber=[D['10']['normalised']['max_camber'],D['11']['normalised']['max_camber']],x_max_camber=[D['10']['normalised']['x_max_camber'],D['11']['normalised']['x_max_camber']],
              reflex_camber=[D['10']['normalised']['reflex_camber'],D['11']['normalised']['reflex_camber']],x_reflex_camber=[D['10']['normalised']['x_reflex_camber'],D['11']['normalised']['x_reflex_camber']],
              inflection_x=[D['10']['normalised']['inflection_x'],D['11']['normalised']['inflection_x']],
              thickness_over_visible_chord=[D['10']['normalised']['thickness_over_visible_chord'],D['11']['normalised']['thickness_over_visible_chord']],
              order=['photo10','photo11'],
              note='not the same strip, so the difference is partly real (neighbouring sections 10 mm apart) and partly noise; the two S shapes have the same sense and their humps and reflex lobes sit at similar chord positions, which is what neighbouring sections held the same way should show')
    D['10']['comparison_with_p11']=comp; D['11']['comparison_with_p10']=comp
    for nm in ['10','11']:
        tmp=O+f'p{nm}.json.tmp_{os.getpid()}'
        with open(tmp,'w') as f: json.dump(D[nm],f,indent=1)
        json.load(open(tmp)); os.replace(tmp,O+f'p{nm}.json')
        n_=D[nm]['normalised']; sc=D[nm]['scale']; tr=D[nm]['trace']
        print(nm,'chord',n_['chord_px'],'arc',n_['arc_px'],'max',n_['max_camber'],'@',n_['x_max_camber'],'reflex',n_['reflex_camber'],'@',n_['x_reflex_camber'],'infl',n_['inflection_x'],n_['n_curvature_sign_changes'])
        print('   slopes free',n_['end_slope_free_deg'],n_['end_slope_free_deg_mean_x002_008'],'fingers',n_['end_slope_fingers_deg'],n_['end_slope_fingers_deg_mean_x092_098'],'mid',n_['mid_slope_deg'],'t/c',n_['thickness_over_visible_chord'])
        print('   scale',sc['px_per_mm_estimate'],sc['px_per_mm_range'],'t_mm',sc['blade_thickness_mm'],'+-',sc['blade_thickness_mm_sigma'],sc['blade_thickness_mm_range'],'hidden',tr['hidden_fraction_estimate'],tr['hidden_fraction_range'],'obliq',D[nm]['perspective']['obliquity_deg'])
        print('   kap',n_['curvature_norm_at_x'],'ey',n_['plus_y_dir_image_uv'],'vis chord mm',sc['visible_chord_mm'],'hump mm',sc['max_camber_mm'],sc['reflex_camber_mm'])
    print('comparison',comp['rms_diff_norm'],comp['max_abs_diff_norm'],'reversed',comp['rms_diff_norm_if_one_trace_reversed'])
    print(json.dumps(ref['cut_chord_mm'])); print(json.dumps(ref['strip_end_obliquity_photo02'])); print(ref['verify_report_present'],ref['orig_backups_present'],ref['source_files_mtime'])
    np.savez(O+'p10_p11_norm.npz',x=NN['10']['xx'],y10=NN['10']['yy'],y11=NN['11']['yy'],k10=NN['10']['kap'],k11=NN['11']['kap'])
main()

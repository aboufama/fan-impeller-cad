# Writes scene.json per view, video_views.json, frames_index.json
import json, os, cv2, numpy as np
OUT='/home/user/fan-cad/work/video'
raw={d['frame']:d for d in json.load(open(f'{OUT}/survey_raw.json'))}
hints=json.load(open(f'{OUT}/hints.json'))
# manual labels from visual review of the contact sheets (sheets/sheet_*.png)
RANGES=[(1,200,'closed','bench'),(201,208,'transition','hand'),(209,446,'open','bench'),(447,450,'transition','hand'),
        (451,468,'closed','hand'),(469,520,'edge','hand'),(521,532,'open','hand'),(533,538,'edge','hand'),
        (539,566,'closed','hand'),(567,574,'transition','hand'),(575,626,'open','hand'),(627,636,'transition','hand'),(637,659,'closed','hand')]
def label(i):
    for a,b,f,s in RANGES:
        if a<=i<=b: return f,s
idx=[]
for i in range(1,660):
    d=raw[i]; f,s=label(i)
    hand=bool(s=='hand' or (191<=i<=212) or d.get('skin_near_fan_px',0)>60)
    idx.append({'frame':i,'file':f'f{i:04d}.png','sharpness_lapvar':round(d['lap_var_full'],1),
                'edge_sharpness':round(d.get('edge_sharp',0),3),'global_shift_px':round(d.get('shift_px',0),2),
                'fan_area_px':d.get('area_px',0),'fan_centroid':[round(d.get('cx',-1),1),round(d.get('cy',-1),1)] if d.get('area_px',0)>0 else None,
                'fan_bbox':d.get('bbox'),'fan_equiv_diam_px':round(float(np.sqrt(4*d.get('area_px',0)/np.pi)),1),
                'fully_in_frame':(not d.get('touches_border',True)),'hand_touching_or_near':hand,
                'face_up':f,'support':s})
json.dump({'note':'224x128 native px. sharpness_lapvar = variance of 3x3 Laplacian over the frame (compare only between neighbouring frames); edge_sharpness = p75 gradient on the rough fan boundary / fan-bench contrast (~1/edge width in px; unreliable where the rough mask is wrong); global_shift_px = phase-correlation shift to the previous frame (motion-blur proxy). fan_* come from a ROUGH tracked colour segmentation (survey_masks.npy): shaded blade undersides are missed, white walls leak in low views (frames ~75-160, 260-345), and the fan is clipped by the bench hull in some frames, so area/bbox/fully_in_frame are approximate (expect +-20 percent, worse in the low views). face_up/support are manual labels by frame range from the contact sheets: closed = closed hub face toward camera/up, open = open underside, edge = hand-held near edge-on, transition = being flipped (blurred). hand_touching_or_near: skin detected next to the fan or hand-held range. Frames 649-659: fan possibly back on the bench (uncertain).',
           'frames':idx},open(f'{OUT}/frames_index.json','w'))
META={ # frame: (face, support, elev_deg, confidence, notes)
2:('closed','bench',60,0.9,'high oblique, whole fan, sharp'),
22:('closed','bench',50,0.9,'high oblique, whole fan'),
37:('closed','bench',38,0.9,'oblique, whole fan'),
46:('closed','bench',30,0.85,'oblique; thin left blade seen near edge-on, its middle part is only a few px wide'),
57:('closed','bench',20,0.75,'low oblique; shaded left blade (bench-coloured underside) not segmented -> inside mask_ignore'),
69:('closed','bench',12,0.7,'low side view; two left blades (shaded undersides) not segmented -> ignore polygons; hub, front blade and right blades good'),
77:('closed','bench',8,0.6,'very low side view; left blades ignored; hub top / far blades lie at the bench far edge against wall -> ignore zone along the top'),
86:('closed','bench',5,0.6,'lowest side view (camera almost at bench level); left blades ignored; top outline in ignore zone'),
94:('closed','bench',8,0.55,'very low side view from a different azimuth; marker lines visible on the front blade; left blades ignored; top outline in ignore zone'),
102:('closed','bench',15,0.7,'low close view, right blade clipped by the image border; shaded left blade ignored'),
113:('closed','bench',15,0.45,'low close view; upper half of the fan is against the white wall -> mask cut at the bench horizon, whole zone ignored; lower outline good'),
123:('closed','bench',15,0.45,'as v0113, other azimuth'),
137:('closed','bench',18,0.5,'low view, other azimuth; upper part against wall/dark objects -> ignore zone'),
148:('closed','bench',15,0.5,'low view, other azimuth; upper part in ignore zone'),
186:('closed','bench',80,0.9,'near top view, one blade clipped by the top border; marker dots on blades visible'),
229:('open','bench',70,0.9,'underside up, near top view; cup interior filled; bottom blade clipped by the border'),
239:('open','bench',65,0.9,'underside up, near top view; bottom blades clipped'),
251:('open','bench',45,0.85,'underside up, oblique; top blade clipped'),
275:('open','bench',15,0.5,'underside up, low side view, top of fan clipped by the border; shaded cup/far-left blades ignored'),
291:('open','bench',8,0.35,'underside up, very low; only the two bright blades are segmented; hub and left blades (bench-coloured) and the wall zone are ignored'),
320:('open','bench',5,0.35,'underside up, lowest; as v0291'),
350:('open','bench',15,0.55,'underside up, low oblique, whole fan in frame; left blades ignored'),
373:('open','bench',30,0.7,'underside up, oblique, close; left blades ignored; top clipped'),
386:('open','bench',55,0.85,'underside up, oblique'),
404:('open','bench',65,0.8,'underside up, near top view; far cup rim region ignored (shaded inner wall confuses the boundary); bottom blade clipped'),
415:('open','bench',40,0.85,'underside up, oblique from another azimuth'),
463:('closed','hand',75,0.85,'hand-held (hand below the frame), closed face toward camera, bottom blade clipped; marker lines visible on the top blade'),
490:('closed','hand',5,0.6,'hand-held, near edge-on (side view of the whole rotor); fingers cover the lower-left blade tip -> ignore; visible face uncertain'),
498:('open','hand',5,0.6,'hand-held, near edge-on; fingers cover the lower-left end -> ignore; visible face uncertain'),
510:('open','hand',10,0.65,'hand-held, near edge-on, cup opening slightly visible; fingers cover the lower-left blade -> ignore'),
529:('open','hand',35,0.6,'hand-held, open side toward camera; one blade lies over the white background at the left border (ignored); fingers at lower left (ignored)'),
606:('open','hand',75,0.75,'hand-held underside close-up (best view of ribs/posts/sleeve); heavily clipped by the border'),
655:('closed','hand',80,0.85,'closed face, near top view at the end of the clip; hand-held from below or back on the bench (uncertain); bottom clipped'),
}
ORDER=[86,77,69,94,57,102,2,37,186,510,498,490,229,251,415,386,373,46,22,463,239,404,137,148,113,123,350,275,529,606,655,291,320]
CORE=[2,37,57,77,86,102,186,229,251,373,415,510]
views=[]
for i in ORDER:
    d=f'{OUT}/v{i:04d}'; a=json.load(open(f'{d}/auto.json')); face,sup,el,conf,notes=META[i]
    blur=a['blur_px_4x']
    m=cv2.imread(f'{d}/mask_fan.png',0); ig=cv2.imread(f'{d}/mask_ignore.png',0)
    assert m.shape==(512,896) and ig.shape==(512,896)
    sc={'id':f'v{i:04d}','kind':'video','source_frame':f'/home/user/fan-cad/video/frames/f{i:04d}.png','frame_number':i,
        'image':'frame_4x.png','image_size':[896,512],'upscale':4,'face_up':face,'support':sup,
        'approx_elevation_deg':el,'approx_elevation_uncertainty_deg':10,
        'sharpness':round(raw[i]['lap_var_full'],1),'edge_sharpness':round(raw[i].get('edge_sharp',0),3),
        'fully_in_frame':(not a['touches_border']) ,'blur_px_estimate':blur,
        'blur_px_note':'median 10-90 percent edge width (px at 4x) across the mask boundary on high-contrast segments; includes the Lanczos upscale (about 4-5 px for a perfectly sharp frame)',
        'boundary_uncertainty_px_4x':round(max(2.0,0.35*(blur or 8)),1),
        'mask_confidence':conf,'mask_area_px':a['area_px4'],'mask_bbox':a['bbox4'],
        'boundary_ignored_fraction':round(a['boundary_ignored_frac'],3),
        'ignore_area_px':int((ig>0).sum()),
        'in_core_subset':i in CORE,'hints_used':hints.get(str(i),{}),
        'notes':notes+'. Mask boundary = 50 percent transition of a local fan/background colour matte at 4x. Honour mask_ignore: inside it the mask is NOT a valid silhouette.'}
    json.dump(sc,open(f'{d}/scene.json','w'),indent=1)
    views.append({k:sc[k] for k in ('id','frame_number','face_up','support','approx_elevation_deg','sharpness','fully_in_frame','blur_px_estimate','boundary_uncertainty_px_4x','mask_confidence','boundary_ignored_fraction','in_core_subset','notes')}|{'dir':d})
json.dump({'note':'Sorted by usefulness (most useful first). All masks/coordinates are in the 4x upscaled frame (896x512); divide by 4 for native 224x128 px. core = recommended subset for optimisation loops.',
           'core':[f'v{i:04d}' for i in CORE],'views':views},open(f'{OUT}/video_views.json','w'),indent=1)
print(len(views),'views;',sum(v['fully_in_frame'] for v in views),'fully in frame')

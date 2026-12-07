# Vortex picture and animation

The impeller (`deliverables/fan.stl`) with the air paths from the stored simulation
(`analysis/cfd/runs/ring_ccw_h077`, read from `../work/grid.vtu`), drawn as tapered glossy strokes on white.

The paths are streamlines of the velocity relative to the impeller, `W = U - omega x r` (1250 rpm), so the view
rides with the wheel: the wheel holds still and the air coils past it. In the room the air swirls far more loosely.
Colour follows the distance from the axis (orange and slate near the axis, blue in the jet, cyan for the outer air).
Strokes are opened up where they would pass in front of the wheel, so it stays visible.

| Step | Command | Output |
|---|---|---|
| Still: trace and cut strokes | `python3 trace_strokes.py` | `work/strokes.npz` |
| Still: tubes + impeller buffers | `python3 build_scene.py` | `web/s_*.bin`, `web/f_*.bin` |
| Still: render | `node shot.js out.png "" 1300` | 2600 px PNG (`deliverables/airflow/fan_vortex.png`) |
| Animation: long paths with travel time | `python3 trace_flow.py` | `work/flow_paths.npz` |
| Animation: tube buffers | `python3 build_flow.py` | `web/c_*.bin`, `web/flow_meta.json` |
| Animation: frames | `node record.js work/frames 30 1080 1.5` | 480 JPEG frames |
| Animation: video | see `make_video.sh` | `deliverables/airflow/fan_vortex.mp4` (the stored clip is the first 8 s, 242 frames: the camera turns about 180 degrees and it does not loop) |

In the animation each stroke travels along its path at the air's own speed, slowed 83 times (0.012 s of air travel
per second of video), and the camera circles the axis once in the 16 s loop. Every stroke repeats a whole number of
times per loop, so the clip loops without a jump. The `.bin` buffers and `work/` are rebuilt by the scripts and not stored.

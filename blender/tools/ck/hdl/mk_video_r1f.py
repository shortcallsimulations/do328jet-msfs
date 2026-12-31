# Blender VSE: image sequences -> one MP4 (12 fps) with a caption per segment.  blender -b --factory-startup --python mk_video.py -- <dir> <out.mp4>
# Close-ups were rendered every frame (24 fps clip) -> at 12 fps they play at half speed; the wide shots every 2nd frame -> real time.
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; D, OUT = a[0], a[1]
SEG = [('w_main_wide', 'Main door: lever turns, stays out while the door is open (real time)'),
       ('w_svc_wide', 'Service door: lever turns, stays out while the door is open (real time)'),
       ('w_bag_wide', 'Baggage door: lever turns, stays out while the door is open (real time)')]
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 960, 600; sc.render.resolution_percentage = 100
sc.render.fps = 12
se = sc.sequence_editor_create()
coll = se.strips if hasattr(se, 'strips') else se.sequences
f = 1; log = []
for pre, cap in SEG:
    fs = sorted(x for x in os.listdir(D) if x.startswith(pre + '_f') and x.endswith('.png'))
    if not fs: log.append('missing ' + pre); continue
    st = coll.new_image(name=pre, filepath=os.path.join(D, fs[0]), channel=1, frame_start=f)
    for x in fs[1:]: st.elements.append(x)
    n = len(fs)
    try: tx = coll.new_effect(name=pre + '_txt', type='TEXT', channel=2, frame_start=f, length=n)
    except TypeError: tx = coll.new_effect(name=pre + '_txt', type='TEXT', channel=2, frame_start=f, frame_end=f + n)
    tx.text = cap; tx.font_size = 24; tx.location = (0.5, 0.05)
    try: tx.use_shadow = True
    except Exception: pass
    log.append((pre, n, f)); f += n
sc.frame_start = 1; sc.frame_end = f - 1
try: sc.render.image_settings.media_type = 'VIDEO'      # Blender 5.x
except Exception: pass
sc.render.image_settings.file_format = 'FFMPEG'
sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
try: sc.render.ffmpeg.constant_rate_factor = 'HIGH'
except Exception: pass
sc.render.filepath = OUT
bpy.ops.render.render(animation=True)
print('VIDEO_DONE', OUT, sc.frame_end, log)

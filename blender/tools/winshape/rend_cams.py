# DO328JET - render-only helper (v0.66 review): renders the open scene from a list of cameras with the scene's own render settings, then
# removes the temporary camera and restores the scene.  Foreground: exec() -> runs in a timer, result json in OUT_DIR/_rend.json.
# Background: blender -b file.blend --python rend_cams.py -- CAMS.json OUT_DIR PREFIX  (used to render the pre-v0.66 backup as "before").
# CAMS json: [{"name", "M" (4x4 world matrix, Blender camera axes), "fov" (deg, horizontal), "res" [w, h], "shift" [x, y] optional}]
import bpy, json, math, os, sys
from mathutils import Matrix
if bpy.app.background and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--')+1:]; CAMS_J, OUT, PREFIX = a[0], a[1], a[2]
else:
    CAMS_J, OUT, PREFIX = globals()['CAMS_J'], globals()['OUT_DIR'], globals().get('PREFIX', 'now')
CAMS = json.load(open(CAMS_J)); os.makedirs(OUT, exist_ok=True)
def _run():
    out = {'done': [], 'file': bpy.data.filepath}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 400; sc.camera = cam; sc.render.resolution_percentage = 100
        for c in CAMS:
            cam.matrix_world = Matrix(c['M']); cd.angle = math.radians(c['fov']); sc.render.resolution_x, sc.render.resolution_y = c['res']
            cd.shift_x, cd.shift_y = c.get('shift', (0.0, 0.0))
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (c['name'], PREFIX)); bpy.ops.render.render(write_still=True); out['done'].append(c['name'])
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']; sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % PREFIX), 'w'))
    return None
if bpy.app.background: _run()
else:
    bpy.app.timers.register(_run, first_interval=0.3); result = {'queued': len(CAMS)}

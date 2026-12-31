# DO328JET cockpit rebuild - isolate render: only objects in SHOW (names or prefixes) are rendered (workbench, RANDOM or MATERIAL colour) from look cameras.
# JOB = {'show': [...], 'cams': {name: [eye, target, f, W, H]}, 'out': folder, 'color': 'RANDOM'|'MATERIAL', 'cull': bool}  -> tools/ck/_cr_iso.json
import bpy, json, time, traceback, os
from mathutils import Vector, Matrix
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_iso.json"
JOB = globals().get('JOB', {})
def _run():
    R = {'ok': False, 'done': []}; t0 = time.time(); sc = bpy.context.scene; rd = sc.render; sh = sc.display.shading; D = bpy.data
    old = dict(cam=sc.camera, eng=rd.engine, rx=rd.resolution_x, ry=rd.resolution_y, rp=rd.resolution_percentage, fp=rd.filepath, light=sh.light, color=sh.color_type,
               studio=sh.studio_light, wsl=sh.use_world_space_lighting, rot=sh.studiolight_rotate_z, cull=sh.show_backface_culling, cav=sh.show_cavity, outl=sh.show_object_outline)
    changed = []
    cd = D.cameras.new('_isoCam'); cam = D.objects.new('_isoCam', cd); sc.collection.objects.link(cam)
    try:
        show = JOB['show']
        for o in D.objects:
            if o.type != 'MESH': continue
            want = (o.name in show or o.name.startswith(tuple(s for s in show if s.endswith('*')) and False)) or any(o.name.startswith(s[:-1]) for s in show if s.endswith('*'))
            if o.hide_render == want: o.hide_render = not want; changed.append(o.name)
        rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.studio_light = 'outdoor.sl'; sh.use_world_space_lighting = True; sh.studiolight_rotate_z = 2.6
        sh.show_backface_culling = JOB.get('cull', False); sh.show_cavity = False; sh.show_object_outline = True; rd.resolution_percentage = 100
        sh.color_type = JOB.get('color', 'RANDOM'); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 50; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
        for n, (E, T, f, W, H) in JOB['cams'].items():
            E = Vector(E); T = Vector(T); z = (E-T).normalized(); x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x)
            M = Matrix(((x.x, y.x, z.x, 0), (x.y, y.y, z.y, 0), (x.z, y.z, z.z, 0), (0, 0, 0, 1))); M.translation = E; cam.matrix_world = M
            rd.resolution_x, rd.resolution_y = W, H; cd.lens = f*36.0/max(W, H); cd.shift_x = cd.shift_y = 0
            rd.filepath = os.path.join(JOB['out'], n + '.png'); bpy.ops.render.render(write_still=True); R['done'].append(n)
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    finally:
        for n in changed:
            o = D.objects[n]; o.hide_render = not o.hide_render
        D.objects.remove(cam); D.cameras.remove(cd)
        sc.camera = old['cam']; rd.engine = old['eng']; rd.resolution_x = old['rx']; rd.resolution_y = old['ry']; rd.resolution_percentage = old['rp']; rd.filepath = old['fp']
        sh.light = old['light']; sh.color_type = old['color']; sh.studio_light = old['studio']; sh.use_world_space_lighting = old['wsl']; sh.studiolight_rotate_z = old['rot']
        sh.show_backface_culling = old['cull']; sh.show_cavity = old['cav']; sh.show_object_outline = old['outl']
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': list(JOB.get('cams', {}))}

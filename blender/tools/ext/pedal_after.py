# v0.60: run build_pedals.py, then render the pedal views (same cameras as pedal_cmp.py) -> tex/fix60/ped_*_v2.png
import bpy, json, os, math, traceback
from mathutils import Vector, Matrix
OUT = r'C:\dev\do328jet\blender\tex\fix60'
CAMS = [('ped_eye', (0.436, 4.15, 3.115), (0.44, 3.05, 2.20), 46, None), ('ped_top', (0.0, 3.45, 4.2), (0.0, 3.45, 2.0), 0, 2.2),
        ('ped_low', (0.10, 3.75, 2.62), (0.42, 2.95, 2.20), 60, None), ('ped_fo', (-0.20, 3.80, 2.75), (-0.45, 2.95, 2.20), 55, None)]
R = {}
def render(tag):
    sc = bpy.context.scene; sh = sc.display.shading
    cd = bpy.data.cameras.new('_pcCam'); cam = bpy.data.objects.new('_pcCam', cd); sc.collection.objects.link(cam)
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, fp=sc.render.filepath, ct=sh.color_type, light=sh.light)
    hid = []
    try:
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 1200; sc.render.resolution_y = 900; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
        cd.clip_start = 0.02
        for nm, C, T, fov, ow in CAMS:
            C = Vector(C); T = Vector(T); fwd = (T-C).normalized()
            upv = Vector((0, 1, 0)) if abs(fwd.z) > 0.99 else Vector((0, 0, 1))
            rgt = fwd.cross(upv).normalized(); up = rgt.cross(fwd)
            if nm == 'ped_top': rgt, up = Vector((-1, 0, 0)), Vector((0, -1, 0))
            cam.matrix_world = Matrix(((rgt.x, up.x, -fwd.x, C.x), (rgt.y, up.y, -fwd.y, C.y), (rgt.z, up.z, -fwd.z, C.z), (0, 0, 0, 1)))
            if ow: cd.type = 'ORTHO'; cd.ortho_scale = ow
            else: cd.type = 'PERSP'; cd.angle = math.radians(fov)
            if nm in ('ped_top', 'ped_low', 'ped_fo'):
                for o in bpy.data.objects:
                    if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('CKPT_Seat', 'CKPT_SeatFleece', 'CKPT_SeatArm')) or
                                                                  (nm == 'ped_top' and (o.matrix_world @ Vector(o.bound_box[6])).z > 2.75)):
                        o.hide_render = True; hid.append(o)
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (nm, tag)); bpy.ops.render.render(write_still=True)
            for o in hid: o.hide_render = False
            hid = []
    finally:
        for o in hid: o.hide_render = False
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.filepath = keep['fp']; sh.color_type = keep['ct']; sh.light = keep['light']
def job():
    try:
        if globals().get('BEFORE'): render('v1')
        g = {'__name__': '__main__'}; P = r'C:\dev\do328jet\blender\build_pedals.py'
        exec(compile(open(P, encoding='utf-8').read(), P, 'exec'), g); R['pedals'] = g.get('PEDALS')
        render('v2')
    except Exception:
        R['err'] = traceback.format_exc()[-2000:]
    json.dump(R, open(os.path.join(OUT, '_pedal_after.json'), 'w'), indent=1, default=str)
    return None
bpy.app.timers.register(job, first_interval=0.2)
result = {'queued': True}

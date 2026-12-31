# quick Workbench renders: CAMS = [(name, C, T, fov, color_type)], OUT_DIR; optional HIDE = name prefixes to hide
import bpy, math, os, json
from mathutils import Vector, Matrix
OUT = globals().get('OUT_DIR', r'C:\dev\do328jet\blender\tex\fix60'); os.makedirs(OUT, exist_ok=True)
CAMS = globals().get('CAMS', []); HIDE = tuple(globals().get('HIDE', ()))
RES = globals().get('RES', (1400, 1000))
def job():
    sc = bpy.context.scene; sh = sc.display.shading
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, fp=sc.render.filepath, ct=sh.color_type, light=sh.light)
    cd = bpy.data.cameras.new('_rsCam'); cam = bpy.data.objects.new('_rsCam', cd); sc.collection.objects.link(cam)
    hid = [o for o in bpy.data.objects if HIDE and o.name.startswith(HIDE) and not o.hide_render]
    for o in hid: o.hide_render = True
    done = []
    try:
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = RES; sh.light = 'STUDIO'
        cd.clip_start = 0.01
        for nm, C, T, fov, ct in CAMS:
            C = Vector(C); T = Vector(T); fwd = (T-C).normalized()
            upv = Vector((0, 1, 0)) if abs(fwd.z) > 0.99 else Vector((0, 0, 1))
            rgt = fwd.cross(upv).normalized(); up = rgt.cross(fwd)
            cam.matrix_world = Matrix(((rgt.x, up.x, -fwd.x, C.x), (rgt.y, up.y, -fwd.y, C.y), (rgt.z, up.z, -fwd.z, C.z), (0, 0, 0, 1)))
            cd.type = 'PERSP'; cd.angle = math.radians(fov); sh.color_type = ct
            sc.render.filepath = os.path.join(OUT, nm+'.png'); bpy.ops.render.render(write_still=True); done.append(nm)
    finally:
        for o in hid: o.hide_render = False
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.filepath = keep['fp']; sh.color_type = keep['ct']; sh.light = keep['light']
        json.dump(done, open(os.path.join(OUT, '_rs.json'), 'w'))
    return None
bpy.app.timers.register(job, first_interval=0.2)
result = {'queued': len(CAMS)}

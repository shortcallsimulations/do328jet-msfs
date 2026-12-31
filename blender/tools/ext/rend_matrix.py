# Workbench renders from full camera matrices (solved photo cameras): CAMS = [(name, M 4x4 world-from-camera (Blender camera axes),
# horizontal fov deg, (W, H), color_type)], OUT_DIR; hides every mesh entirely aft of Y_HIDE (the camera sits in the cabin) plus the
# HIDE name prefixes; restores everything afterwards.  Writes <OUT_DIR>\_rm.json with the rendered names.
import bpy, math, os, json
from mathutils import Vector, Matrix
OUT = globals().get('OUT_DIR', r'C:\dev\do328jet\blender\tex\fix60\photocam'); os.makedirs(OUT, exist_ok=True)
CAMS = globals().get('CAMS', []); Y_HIDE = globals().get('Y_HIDE', 4.75)
HIDE = tuple(globals().get('HIDE', ('INT_EnvOccluder', 'REF_', 'BAKE_', 'CUT', 'BP_')))
def job():
    sc = bpy.context.scene; sh = sc.display.shading
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, fp=sc.render.filepath, ct=sh.color_type, light=sh.light)
    cd = bpy.data.cameras.new('_rmCam'); cam = bpy.data.objects.new('_rmCam', cd); sc.collection.objects.link(cam)
    hid = []
    for o in bpy.data.objects:
        if o.hide_render or o.type not in ('MESH', 'CURVE', 'FONT'): continue
        if o.name.startswith(HIDE): hid.append(o); continue
        if o.name == 'FUS_Body': continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(p.y for p in bb) > Y_HIDE: hid.append(o)
    for o in hid: o.hide_render = True
    done = []
    try:
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; cd.clip_start = 0.02; cd.sensor_fit = 'HORIZONTAL'
        for nm, M, fov, res, ct in CAMS:
            cam.matrix_world = Matrix(M); cd.type = 'PERSP'; cd.angle = math.radians(fov); sh.color_type = ct
            sc.render.resolution_x, sc.render.resolution_y = res
            sc.render.filepath = os.path.join(OUT, nm+'.png'); bpy.ops.render.render(write_still=True); done.append(nm)
    finally:
        for o in hid: o.hide_render = False
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.filepath = keep['fp']; sh.color_type = keep['ct']; sh.light = keep['light']
        json.dump(done, open(os.path.join(OUT, '_rm.json'), 'w'))
    return None
bpy.app.timers.register(job, first_interval=0.2)
result = {'queued': len(CAMS)}

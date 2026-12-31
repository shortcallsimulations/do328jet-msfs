# v0.60 item 4 preview: rudder pedals (+ supports, adjust cranks) centred on the seat / yoke centreline BL +-0.436 (were on COL_X 0.525).
# Renders before / after (Workbench) from the captain's eye and from above, then puts the pedals back.  Overlap check after the move.
import bpy, math, os, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OUT = r'C:\dev\do328jet\blender\tex\fix60'; os.makedirs(OUT, exist_ok=True)
DX = 0.525-0.436
MOVE = {'L': ['CKPT_Pedal_L1', 'CKPT_Pedal_L2', 'CKPT_PedalSupport_L', 'CKPT_PedalCrank_L'],
        'R': ['CKPT_Pedal_R1', 'CKPT_Pedal_R2', 'CKPT_PedalSupport_R', 'CKPT_PedalCrank_R']}
CAMS = [('ped_eye', (0.436, 4.15, 3.115), (0.44, 3.05, 2.20), 46, None), ('ped_top', (0.0, 3.45, 4.2), (0.0, 3.45, 2.0), 0, 2.2)]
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
            if nm == 'ped_top': rgt, up = Vector((-1, 0, 0)), Vector((0, -1, 0))     # nose up the image, captain on the left
            cam.matrix_world = Matrix(((rgt.x, up.x, -fwd.x, C.x), (rgt.y, up.y, -fwd.y, C.y), (rgt.z, up.z, -fwd.z, C.z), (0, 0, 0, 1)))
            if ow: cd.type = 'ORTHO'; cd.ortho_scale = ow
            else: cd.type = 'PERSP'; cd.angle = math.radians(fov)
            # from above: hide what covers the footwell (glareshield, panel group tops, lining ceiling, overhead)
            if nm == 'ped_top':
                for o in bpy.data.objects:
                    if o.type == 'MESH' and not o.hide_render and (o.matrix_world @ Vector(o.bound_box[6])).z > 2.75: o.hide_render = True; hid.append(o)
            sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (nm, tag)); bpy.ops.render.render(write_still=True)
            for o in hid: o.hide_render = False
            hid = []
    finally:
        for o in hid: o.hide_render = False
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.filepath = keep['fp']; sh.color_type = keep['ct']; sh.light = keep['light']
def move(sign):
    for s, names in MOVE.items():
        d = -DX if s == 'L' else DX
        for n in names:
            o = bpy.data.objects.get(n)
            if o: o.matrix_world = Matrix.Translation((sign*d, 0, 0)) @ o.matrix_world
    bpy.context.view_layer.update()
def tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    T_ = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T_
def clashes():
    out = {}
    mv = [n for v in MOVE.values() for n in v]
    T = {n: tree(bpy.data.objects[n]) for n in mv if bpy.data.objects.get(n)}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name in mv or not any(c.name.startswith('INT') for c in o.users_collection): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(p.z for p in bb) > 2.7 or max(p.y for p in bb) < 2.8 or min(p.y for p in bb) > 3.3: continue
        to = tree(o)
        for n, tn in T.items():
            k = len(tn.overlap(to))
            if k: out.setdefault(n, {})[o.name] = k
    return out
R = {}
def job():
    try:
        R['before'] = clashes(); render('before'); move(1); R['after'] = clashes(); render('after')
    except Exception as e:
        import traceback; R['err'] = traceback.format_exc()[-1500:]
    finally:
        move(-1); R['restored'] = [round(bpy.data.objects['CKPT_Pedal_L1'].matrix_world.translation.x, 4)]
        json.dump(R, open(os.path.join(OUT, '_pedal_cmp.json'), 'w'), indent=1)
    return None
bpy.app.timers.register(job, first_interval=0.2)
result = {'queued': True}

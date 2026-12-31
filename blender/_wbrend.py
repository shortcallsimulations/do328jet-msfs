# DO328JET - workbench diagnostic render (object colours) from photo / look-at cameras; exec with CAMS (as _camrend) and optional
# BORDER {name: (x0, y0, x1, y1) fractions, y from the bottom}, COLOR 'RANDOM' | 'OBJECT' | 'MATERIAL'.  Writes _wb_<name>.png.
import bpy, json, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
CAMS = globals().get('CAMS', []); BORDER = globals().get('BORDER', {}); COLOR = globals().get('COLOR', 'RANDOM')
def _go():
    sc = bpy.context.scene; r = sc.render; keep = dict(cam=sc.camera, eng=r.engine, rx=r.resolution_x, ry=r.resolution_y, fp=r.filepath,
        ub=r.use_border, cb=r.use_crop_to_border, ct=sc.display.shading.color_type, lt=sc.display.shading.light, xr=sc.display.shading.show_xray,
        bf=sc.display.shading.show_backface_culling)
    hid = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_')) or 'Glass' in o.name or
                any(c.name == 'EXT_Glass' for c in o.users_collection) or o.get('msfs_env_occluder')):
            hid.append(o); o.hide_render = True
    cd = bpy.data.cameras.new('_wbCam'); cam = bpy.data.objects.new('_wbCam', cd); sc.collection.objects.link(cam); cd.clip_start = 0.02; cd.clip_end = 60
    done = []
    try:
        r.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = COLOR; sc.display.shading.light = 'STUDIO'
        sc.display.shading.show_backface_culling = False; sc.camera = cam
        for c in CAMS:
            R = c['R']; X = Vector(R[0]); Y = -Vector(R[1]); Z = -Vector(R[2])
            M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C']); cam.matrix_world = M
            r.resolution_x = c['W']; r.resolution_y = c['H']; r.resolution_percentage = 100; cd.angle = 2*math.atan(c['W']/2/c['f'])
            b = BORDER.get(c['name'])
            r.use_border = bool(b); r.use_crop_to_border = bool(b)
            if b: r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = b
            r.filepath = SCR+"\\_wb_%s.png" % c['name']; bpy.ops.render.render(write_still=True); done.append(c['name'])
    finally:
        sc.camera = keep['cam']; r.engine = keep['eng']; r.resolution_x = keep['rx']; r.resolution_y = keep['ry']; r.filepath = keep['fp']
        r.use_border = keep['ub']; r.use_crop_to_border = keep['cb']; sc.display.shading.color_type = keep['ct']; sc.display.shading.light = keep['lt']
        sc.display.shading.show_backface_culling = keep['bf']
        for o in hid: o.hide_render = False
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        json.dump({'done': done}, open(SCR+r"\_wb_result.json", 'w'))
    return None

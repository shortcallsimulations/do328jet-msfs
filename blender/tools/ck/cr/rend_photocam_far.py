# FAR variant of rend_photocam.py (2026-10-18): per-camera clip_end (telephoto photo cameras hundreds of metres away), world lighting.
# DO328JET - cockpit review: render the model from solved photo cameras (review only; nothing in the model is changed or saved).
# exec() with CAMS = [{'name', 'R' (world -> cam rows: x right, y down, z fwd), 'C', 'f' (px), 'cx', 'cy' (principal-point offset
# from the image centre, px), 'W', 'H'}], OUT (folder), MODES (subset of 'mat', 'id').  Workbench, back faces culled (as the sim
# culls the closed exterior skin from inside), glazing / cutters / click spots / wipers hidden.  Writes <name>_<mode>.png + result.
import bpy, os, math, json
from mathutils import Vector, Matrix
HIDE = list(globals().get('HIDE', []))
CAMS = globals().get('CAMS', []); OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\ck_v075"); MODES = globals().get('MODES', ['mat', 'id'])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; rd = sc.render; sh = sc.display.shading; D = bpy.data
OLD = dict(cam=sc.camera, eng=rd.engine, rx=rd.resolution_x, ry=rd.resolution_y, rp=rd.resolution_percentage, fp=rd.filepath,
           light=sh.light, color=sh.color_type, studio=sh.studio_light, wsl=sh.use_world_space_lighting, rot=sh.studiolight_rotate_z,
           cull=sh.show_backface_culling, cav=sh.show_cavity, outl=sh.show_object_outline, film=rd.film_transparent)
hid = []
RV = {'done': [], 'hidden': 0}
cd = D.cameras.new('_ckCam'); cam = D.objects.new('_ckCam', cd); sc.collection.objects.link(cam)
try:
    for o in D.objects:
        if o.type != 'MESH' or o.hide_render: continue
        cols = [c.name for c in o.users_collection]
        if (o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'GLASS_', 'FUS_Wiper', 'LIVE_')) or 'EXT_Glass' in cols or o.get('msfs_env_occluder')
                or o.name == 'INT_EnvOccluder' or o.name in HIDE or o.name.startswith(tuple(HIDE)) or (o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials))):
            o.hide_render = True; hid.append(o)
    RV['hidden'] = len(hid)
    rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.studio_light = globals().get('SL', 'forest.exr' if False else 'outdoor.sl'); sh.use_world_space_lighting = bool(globals().get('WSL', True))
    sh.studiolight_rotate_z = 2.6; sh.show_backface_culling = True; sh.show_cavity = False; sh.show_object_outline = False
    rd.film_transparent = False; rd.resolution_percentage = 100
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.02; cd.clip_end = 40
    sc.camera = cam
    for c in CAMS:
        R = c['R']; X = Vector(R[0]); Y = -Vector(R[1]); Z = -Vector(R[2])
        M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C'])
        cam.matrix_world = M
        W, H = int(c['W']), int(c['H']); s = c.get('scale', 1)
        rd.resolution_x, rd.resolution_y = int(W*s), int(H*s)
        cd.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'
        big = max(W, H)
        if 'ortho' in c:                                   # panel-normal orthographic view: ortho = width of the image in m
            cd.type = 'ORTHO'; cd.ortho_scale = c['ortho']; cd.shift_x = cd.shift_y = 0.0
        else:
            cd.type = 'PERSP'; cd.lens = c['f']*36.0/big
            cd.shift_x = -c.get('cx', 0.0)/big; cd.shift_y = c.get('cy', 0.0)/big      # principal point at (W/2+cx, H/2+cy), y down
        cd.sensor_width = 36.0; cd.sensor_height = 36.0; cd.clip_start = c.get('clip', 0.02); cd.clip_end = c.get('clip_end', 40)
        for m in MODES:
            sh.color_type = 'MATERIAL' if m == 'mat' else 'RANDOM'
            rd.filepath = os.path.join(OUT, '%s_%s.png' % (c['name'], m)); bpy.ops.render.render(write_still=True); RV['done'].append('%s_%s' % (c['name'], m))
finally:
    for o in hid: o.hide_render = False
    sc.camera = OLD['cam']; rd.engine = OLD['eng']; rd.resolution_x, rd.resolution_y, rd.resolution_percentage, rd.filepath = OLD['rx'], OLD['ry'], OLD['rp'], OLD['fp']
    sh.light = OLD['light']; sh.color_type = OLD['color']; sh.studio_light = OLD['studio']; sh.use_world_space_lighting = OLD['wsl']
    sh.studiolight_rotate_z = OLD['rot']; sh.show_backface_culling = OLD['cull']; sh.show_cavity = OLD['cav']; sh.show_object_outline = OLD['outl']
    rd.film_transparent = OLD['film']
    D.objects.remove(cam); D.cameras.remove(cd)
result = RV

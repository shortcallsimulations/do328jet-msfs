# DO328JET nose-shoulder study: exterior-only RGBA renders from solved photo cameras (review only, nothing saved).
# exec with CAMS (list of dicts: name, R rows x-right/y-down/z-fwd, C, f, cx, cy, W, H, scale), OUT, MODE 'mat' | 'flat'.
# Only objects in EXT_* collections are rendered (cockpit / cabin hidden), film transparent -> alpha = silhouette.  Timer job.
import bpy, os, json, time, traceback
from mathutils import Vector, Matrix
RP = r"C:\dev\do328jet\blender\tools\ck\_ns_rend.json"
CAMS = globals().get('CAMS', []); OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\ns"); MODE = globals().get('MODE', 'mat')
EXTRA_HIDE = tuple(globals().get('EXTRA_HIDE', ()))
FORCE_SHOW = list(globals().get('FORCE_SHOW', []))   # objects outside EXT_* to render (review copies)
SHOW_COLLS = list(globals().get('SHOW_COLLS', []))
SWAP = dict(globals().get('SWAP', {}))            # object -> mesh name used for this render only
def _run():
    R = {'ok': False, 'done': []}; t0 = time.time(); D = bpy.data; sc = bpy.context.scene; rd = sc.render; sh = sc.display.shading
    os.makedirs(OUT, exist_ok=True)
    OLD = dict(cam=sc.camera, eng=rd.engine, rx=rd.resolution_x, ry=rd.resolution_y, rp=rd.resolution_percentage, fp=rd.filepath, light=sh.light,
               color=sh.color_type, scol=tuple(sh.single_color), studio=sh.studio_light, wsl=sh.use_world_space_lighting, rot=sh.studiolight_rotate_z,
               cull=sh.show_backface_culling, cav=sh.show_cavity, outl=sh.show_object_outline, film=rd.film_transparent, fmt=rd.image_settings.color_mode)
    hid = []; colstate = []
    for cn in SHOW_COLLS:
        c = D.collections.get(cn)
        if c: colstate.append((c, c.hide_render)); c.hide_render = False
    shown = []; swapped = []
    for on, mn in SWAP.items():
        o = D.objects.get(on); m = D.meshes.get(mn)
        if o and m: swapped.append((o, o.data)); o.data = m
    cd = D.cameras.new('_nsCam'); cam = D.objects.new('_nsCam', cd); sc.collection.objects.link(cam)
    try:
        for o in D.objects:
            if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
            cols = [c.name for c in o.users_collection]
            ext = any(c.startswith('EXT_') for c in cols)
            bad = o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'LIVE_', 'GLASS_')) or o.name in ('INT_EnvOccluder',) or o.get('msfs_env_occluder') \
                  or o.name.startswith(EXTRA_HIDE) or 'EXT_Glass' in cols
            if o.name in FORCE_SHOW: continue
            if (not ext) or bad: o.hide_render = True; hid.append(o)
        for n in FORCE_SHOW:
            o = D.objects.get(n)
            if o and o.hide_render: o.hide_render = False; shown.append(o)
        R['hidden'] = len(hid)
        rd.engine = 'BLENDER_WORKBENCH'; sh.light = 'STUDIO'; sh.studio_light = 'outdoor.sl'; sh.use_world_space_lighting = True; sh.studiolight_rotate_z = 2.6
        sh.show_backface_culling = True; sh.show_cavity = False; sh.show_object_outline = False; rd.film_transparent = True
        rd.image_settings.color_mode = 'RGBA'; rd.resolution_percentage = 100
        if MODE == 'flat': sh.light = 'FLAT'; sh.color_type = 'SINGLE'; sh.single_color = (1, 1, 1)
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 0.05; cd.clip_end = 1000; sc.camera = cam
        for c in CAMS:
            Rr = c['R']; X = Vector(Rr[0]); Y = -Vector(Rr[1]); Z = -Vector(Rr[2])
            M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C']); cam.matrix_world = M
            W, H = int(c['W']), int(c['H']); s = c.get('scale', 1.0); rd.resolution_x, rd.resolution_y = int(W*s), int(H*s)
            big = max(W, H); cd.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'; cd.type = 'PERSP'
            cd.lens = c['f']*36.0/big; cd.shift_x = -c['cx']/big; cd.shift_y = c['cy']/big
            rd.filepath = os.path.join(OUT, c['name'] + '_' + MODE + '.png'); bpy.ops.render.render(write_still=True); R['done'].append(c['name'])
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    finally:
        for o in hid: o.hide_render = False
        for o in shown: o.hide_render = True
        for c, h in colstate: c.hide_render = h
        for o, m in swapped: o.data = m
        sc.camera = OLD['cam']; rd.engine = OLD['eng']; rd.resolution_x, rd.resolution_y = OLD['rx'], OLD['ry']; rd.resolution_percentage = OLD['rp']
        rd.filepath = OLD['fp']; sh.light = OLD['light']; sh.color_type = OLD['color']; sh.single_color = OLD['scol']; sh.studio_light = OLD['studio']
        sh.use_world_space_lighting = OLD['wsl']; sh.studiolight_rotate_z = OLD['rot']; sh.show_backface_culling = OLD['cull']; sh.show_cavity = OLD['cav']
        sh.show_object_outline = OLD['outl']; rd.film_transparent = OLD['film']; rd.image_settings.color_mode = OLD['fmt']
        D.objects.remove(cam); D.cameras.remove(cd)
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': [c['name'] for c in CAMS]}

# DO328JET - generic Workbench review renders (studio light): each mode shows one object set.  exec() with
#   SETS = {mode: spec}; spec = list of object names, or {'ctx': True, 'minus': [...], 'plus': [...]} = the whole exterior as it
#   renders today (minus / plus objects), and CAMS = [{'name', 'C', 'T', 'up'?, 'fov' | 'ortho_w', 'W', 'H', 'modes', 'rot'?}].
#   Optional SHOW_COLLS = [collection names to un-hide for rendering], WIRES = {object: thickness} (Wireframe modifier 'W').
# Writes <OUT_DIR>\<name>_<mode>[_r<rot>].png and <OUT_DIR>\_rend_sets.json.  Restores every visibility / setting it touches.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
OUT_DIR = globals().get('OUT_DIR', r"C:\dev\do328jet\blender\tex\review_sets"); RES = os.path.join(OUT_DIR, "_rend_sets.json")
CAMS = globals().get('CAMS', []); SETS = globals().get('SETS', {}); SHOW_COLLS = globals().get('SHOW_COLLS', []); WIRES = globals().get('WIRES', {})
SKIP_CTX = ('CUT', 'REF_', 'BAKE_', 'BP_', 'TRIAL', '_cr', 'FUSQ_', 'DORQ_', 'PROP_', 'BELQ_')
def _run():
    out = {'done': [], 'err': None}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    os.makedirs(OUT_DIR, exist_ok=True)
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format, film=sc.render.film_transparent)
    sh = sc.display.shading
    keep_sh = dict(light=sh.light, ct=sh.color_type, cav=sh.show_cavity, shd=sh.show_shadows, xr=sh.show_xray, spec=sh.show_specular_highlight,
                   ol=sh.show_object_outline, rot=sh.studiolight_rotate_z, wsl=sh.use_world_space_lighting)
    wcol = tuple(sc.world.color) if sc.world else None
    vis = {o.name: o.hide_render for o in bpy.data.objects}
    CH = {n: bpy.data.collections[n].hide_render for n in SHOW_COLLS if n in bpy.data.collections}
    WK = {n: bpy.data.objects[n].modifiers['W'].thickness for n in WIRES if n in bpy.data.objects and 'W' in bpy.data.objects[n].modifiers}
    try:
        for n in CH: bpy.data.collections[n].hide_render = False
        for n, t in WIRES.items():
            if n in WK: bpy.data.objects[n].modifiers['W'].thickness = t
        base = set(n for n, h in vis.items() if not h and not n.startswith(SKIP_CTX) and bpy.data.objects[n].type == 'MESH')
        sets = {}
        for m, s in SETS.items():
            sets[m] = ((base-set(s.get('minus', [])))|set(s.get('plus', []))) if isinstance(s, dict) else set(s)
        cd = bpy.data.cameras.new('_rsCam'); cam = bpy.data.objects.new('_rsCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 100
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False; sh.show_shadows = False; sh.show_xray = False
        sh.show_specular_highlight = True; sh.show_object_outline = False
        if sc.world: sc.world.color = (0.40, 0.41, 0.43)
        try: sc.display.render_aa = globals().get('AA', '8')
        except Exception: pass
        for c in CAMS:
            C = Vector(c['C']); T = Vector(c['T']); up = Vector(c.get('up', (0, 0, 1)))
            fwd = (T-C).normalized(); rgt = fwd.cross(up).normalized(); upp = rgt.cross(fwd)
            cam.matrix_world = Matrix(((rgt.x, upp.x, -fwd.x, C.x), (rgt.y, upp.y, -fwd.y, C.y), (rgt.z, upp.z, -fwd.z, C.z), (0, 0, 0, 1)))
            if 'ortho_w' in c: cd.type = 'ORTHO'; cd.ortho_scale = c['ortho_w']
            else: cd.type = 'PERSP'; cd.angle = math.radians(c.get('fov', 35))
            sc.render.resolution_x = c['W']; sc.render.resolution_y = c['H']
            for rot in c.get('rot', [None]):
                sh.use_world_space_lighting = True if rot is not None else keep_sh['wsl']
                sh.studiolight_rotate_z = keep_sh['rot'] if rot is None else math.radians(rot)
                for mode in c['modes']:
                    show = sets[mode]
                    for o in bpy.data.objects:
                        if o.type in ('MESH', 'CURVE', 'FONT'): o.hide_render = o.name not in show
                    bpy.context.view_layer.update()
                    nm = '%s_%s%s' % (c['name'], mode, '' if rot is None else '_r%d' % rot)
                    sc.render.filepath = os.path.join(OUT_DIR, nm+'.png'); bpy.ops.render.render(write_still=True); out['done'].append(nm)
                    json.dump(out, open(RES, 'w'), indent=1)
    except Exception:
        out['err'] = traceback.format_exc()
    finally:
        for n, h in vis.items():
            o = bpy.data.objects.get(n)
            if o: o.hide_render = h
        for n, h in CH.items(): bpy.data.collections[n].hide_render = h
        for n, t in WK.items(): bpy.data.objects[n].modifiers['W'].thickness = t
        for o in tmp:
            d = o.data; bpy.data.objects.remove(o, do_unlink=True)
            try: bpy.data.cameras.remove(d)
            except Exception: pass
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['pct']; sc.render.filepath = keep['fp']; sc.render.image_settings.file_format = keep['fmt']
        sc.render.film_transparent = keep['film']
        sh.light = keep_sh['light']; sh.color_type = keep_sh['ct']; sh.show_cavity = keep_sh['cav']; sh.show_shadows = keep_sh['shd']
        sh.show_xray = keep_sh['xr']; sh.show_specular_highlight = keep_sh['spec']; sh.show_object_outline = keep_sh['ol']
        sh.studiolight_rotate_z = keep_sh['rot']; sh.use_world_space_lighting = keep_sh['wsl']
        if sc.world and wcol: sc.world.color = wcol
        out['t'] = round(time.time()-t0, 1); out['finished'] = True
        json.dump(out, open(RES, 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [c['name'] for c in CAMS]}

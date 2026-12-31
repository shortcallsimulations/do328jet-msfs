# DO328JET - step 4a review renders: dorsal fin v3f (today) vs the v3g proposal (PROP_DorsalFin, prop_dorsal_v3g.py).
# Workbench, studio light, the whole exterior as it renders today; each mode in MODES (default now / a / b) swaps EMP_DorsalFin for a
# PROP_ variant (None = today).  exec() with CAMS = [{'name', 'C', 'T', 'up'?, 'fov' | 'ortho_w', 'W', 'H', 'rot' (world-space studio
# light rotation, deg, optional list)}]; writes <OUT>\<name>_<mode>[_r<rot>].png and _rend_dorsal_g.json.  Restores everything.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\tail_v074"); RES = os.path.join(OUT, "_rend_dorsal_g.json")
CAMS = globals().get('CAMS', [])
MODES = globals().get('MODES', {'now': None, 'a': 'PROP_DorsalFin_a', 'b': 'PROP_DorsalFin_b'})
SKIP = ('CUT', 'REF_', 'BAKE_', 'BP_', 'TRIAL', '_cr', 'FUSQ_', 'PROP_')
def _run():
    out = {'done': [], 'err': None}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    os.makedirs(OUT, exist_ok=True)
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format, film=sc.render.film_transparent)
    sh = sc.display.shading
    keep_sh = dict(light=sh.light, ct=sh.color_type, cav=sh.show_cavity, shd=sh.show_shadows, xr=sh.show_xray, spec=sh.show_specular_highlight,
                   ol=sh.show_object_outline, rot=sh.studiolight_rotate_z, wsl=sh.use_world_space_lighting)
    wcol = tuple(sc.world.color) if sc.world else None
    vis = {o.name: o.hide_render for o in bpy.data.objects}
    PC = bpy.data.collections.get('PROP_Tail'); pc_hide = PC.hide_render if PC else None
    try:
        if PC: PC.hide_render = False
        base = set(n for n, h in vis.items() if not h and not n.startswith(SKIP) and bpy.data.objects[n].type == 'MESH')
        sets = {m: (base if p is None else (base-{'EMP_DorsalFin'})|{p}) for m, p in MODES.items()}
        cd = bpy.data.cameras.new('_rdCam'); cam = bpy.data.objects.new('_rdCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 100
        sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = False; sh.show_shadows = False; sh.show_xray = False
        sh.show_specular_highlight = True; sh.show_object_outline = False
        if sc.world: sc.world.color = (0.40, 0.41, 0.43)
        try: sc.display.render_aa = '8'
        except Exception: pass
        for c in CAMS:
            C = Vector(c['C']); T = Vector(c['T']); up = Vector(c.get('up', (0, 0, 1)))
            fwd = (T-C).normalized(); rgt = fwd.cross(up).normalized(); upp = rgt.cross(fwd)
            cam.matrix_world = Matrix(((rgt.x, upp.x, -fwd.x, C.x), (rgt.y, upp.y, -fwd.y, C.y), (rgt.z, upp.z, -fwd.z, C.z), (0, 0, 0, 1)))
            if 'ortho_w' in c: cd.type = 'ORTHO'; cd.ortho_scale = c['ortho_w']
            else: cd.type = 'PERSP'; cd.angle = math.radians(c.get('fov', 35))
            sc.render.resolution_x = c['W']; sc.render.resolution_y = c['H']
            for rot in c.get('rot', [None]):
                sh.use_world_space_lighting = rot is not None and True or keep_sh['wsl']
                sh.studiolight_rotate_z = keep_sh['rot'] if rot is None else math.radians(rot)
                for mode in MODES:
                    show = sets[mode]
                    for o in bpy.data.objects:
                        if o.type in ('MESH', 'CURVE', 'FONT'): o.hide_render = o.name not in show
                    bpy.context.view_layer.update()
                    nm = '%s_%s%s' % (c['name'], mode, '' if rot is None else '_r%d' % rot)
                    sc.render.filepath = os.path.join(OUT, nm+'.png'); bpy.ops.render.render(write_still=True); out['done'].append(nm)
                    json.dump(out, open(RES, 'w'), indent=1)
    except Exception:
        out['err'] = traceback.format_exc()
    finally:
        for n, h in vis.items():
            o = bpy.data.objects.get(n)
            if o: o.hide_render = h
        if PC: PC.hide_render = pc_hide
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

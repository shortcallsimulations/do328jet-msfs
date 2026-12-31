# DO328JET - exterior pass step 3 review renders (Workbench, studio light): today's aft fuselage vs the quad rebuild
# (build_fusquad_aft.py).  Same as rend_quad.py with the aft object set.  exec() with CAMS = [{'name', 'C', 'T', 'up'?, 'fov' (deg) |
# 'ortho_w' (m), 'W', 'H', 'modes', 'wire' (m)}].
# Modes: now_wire / new_wire   = outer skin aft of STA 16.43 only (FUSQ_AftCur / FUSQ_Aft_Outer) + wire twin
#        now_shade / new_shade = skin only (FUS_Body / FUSQ_Aft + FUSQ_AftFwd), openings empty
#        newN_shade            = as new_shade with today's surface normals on the new skin (aft_surface_normals.py, FUSQ_AftN)
#        now_ctx / new_ctx     = the whole exterior as it renders today, FUS_Body swapped for today's forward skin + the new aft
#        full_ctx              = the whole quad fuselage (FUS_Barrel nose + barrel, parked, + the new aft) in place of FUS_Body
# Writes <OUT_DIR>\<name>_<mode>.png and _rend_quad_aft.json.  Restores every visibility / setting it touches.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
OUT_DIR = globals().get('OUT_DIR', r"C:\dev\do328jet\blender\tex\fusquad_aft"); RES = r"C:\dev\do328jet\blender\_rend_quad_aft.json"
CAMS = globals().get('CAMS', [])
SKIP_CTX = ('CUT', 'REF_', 'BAKE_', 'BP_', 'TRIAL', '_cr')
def _run():
    out = {'done': [], 'err': None}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    os.makedirs(OUT_DIR, exist_ok=True)
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format, film=sc.render.film_transparent)
    sh = sc.display.shading
    keep_sh = dict(light=sh.light, ct=sh.color_type, cav=sh.show_cavity, shd=sh.show_shadows, xr=sh.show_xray, spec=sh.show_specular_highlight,
                   ol=sh.show_object_outline)
    wcol = tuple(sc.world.color) if sc.world else None
    vis = {o.name: o.hide_render for o in bpy.data.objects}
    CQ = bpy.data.collections.get('QUAD_Aft'); cq_hide = CQ.hide_render if CQ else None
    W = [bpy.data.objects.get(n) for n in ('FUSQ_Aft_Wire', 'FUSQ_AftCur_Wire')]
    wthk = [w.modifiers['W'].thickness for w in W if w]
    try:
        if CQ: CQ.hide_render = False
        base_ctx = set(n for n, h in vis.items() if not h and not n.startswith(SKIP_CTX) and not n.startswith('FUSQ_')
                       and bpy.data.objects[n].type == 'MESH')
        sets = {'now_wire': {'FUSQ_AftCur', 'FUSQ_AftCur_Wire'}, 'new_wire': {'FUSQ_Aft_Outer', 'FUSQ_Aft_Wire'},
                'now_shade': {'FUS_Body'}, 'new_shade': {'FUSQ_Aft', 'FUSQ_AftFwd'}, 'newN_shade': {'FUSQ_AftN', 'FUSQ_AftFwd'},
                'now_ctx': base_ctx, 'new_ctx': (base_ctx-{'FUS_Body'})|{'FUSQ_Aft', 'FUSQ_AftFwd'},
                'full_ctx': (base_ctx-{'FUS_Body'})|{'FUSQ_Aft', 'FUS_Barrel'}}
        cd = bpy.data.cameras.new('_rqCam'); cam = bpy.data.objects.new('_rqCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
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
            M = Matrix(((rgt.x, upp.x, -fwd.x, C.x), (rgt.y, upp.y, -fwd.y, C.y), (rgt.z, upp.z, -fwd.z, C.z), (0, 0, 0, 1)))
            cam.matrix_world = M
            if 'ortho_w' in c: cd.type = 'ORTHO'; cd.ortho_scale = c['ortho_w']
            else: cd.type = 'PERSP'; cd.angle = math.radians(c.get('fov', 35))
            sc.render.resolution_x = c['W']; sc.render.resolution_y = c['H']
            for w in W:
                if w: w.modifiers['W'].thickness = c.get('wire', 0.0025)
            for mode in c['modes']:
                show = sets[mode]
                for o in bpy.data.objects:
                    if o.type in ('MESH', 'CURVE', 'FONT'): o.hide_render = o.name not in show
                bpy.context.view_layer.update()
                sc.render.filepath = os.path.join(OUT_DIR, '%s_%s.png' % (c['name'], mode))
                bpy.ops.render.render(write_still=True); out['done'].append('%s_%s' % (c['name'], mode))
                json.dump(out, open(RES, 'w'), indent=1)
    except Exception:
        out['err'] = traceback.format_exc()
    finally:
        for n, h in vis.items():
            o = bpy.data.objects.get(n)
            if o: o.hide_render = h
        for w, t in zip([w for w in W if w], wthk): w.modifiers['W'].thickness = t
        if CQ: CQ.hide_render = cq_hide
        for o in tmp:
            d = o.data; bpy.data.objects.remove(o, do_unlink=True)
            try: bpy.data.cameras.remove(d)
            except Exception: pass
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['pct']; sc.render.filepath = keep['fp']; sc.render.image_settings.file_format = keep['fmt']
        sc.render.film_transparent = keep['film']
        sh.light = keep_sh['light']; sh.color_type = keep_sh['ct']; sh.show_cavity = keep_sh['cav']; sh.show_shadows = keep_sh['shd']
        sh.show_xray = keep_sh['xr']; sh.show_specular_highlight = keep_sh['spec']; sh.show_object_outline = keep_sh['ol']
        if sc.world and wcol: sc.world.color = wcol
        out['t'] = round(time.time()-t0, 1); out['finished'] = True
        json.dump(out, open(RES, 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [c['name'] for c in CAMS]}

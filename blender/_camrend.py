# DO328JET - render from a solved photo camera (Eevee).  exec() with CAMS = [{'name', 'R' (world->cam rows: x right, y down, z fwd),
# 'C', 'f' (px), 'W', 'H', 'scale'}] from a bpy.app.timers callback; writes _cr_<name>.png + _camrend_result.json.  Glazing hidden,
# working colours copied into the Principled nodes (as _csrend.py), temporary lights.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_camrend_result.json"
CAMS = globals().get('CAMS', [])
def _run():
    out = {'done': [], 't': 0}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format)
    hid = []; mats = []
    try:
        for o in bpy.data.objects:
            if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_')) or
                    any(c.name in ('EXT_Glass',) for c in o.users_collection) or 'Glass' in o.name or 'Glazing' in o.name):
                hid.append(o); o.hide_render = True
            elif o.type == 'MESH' and not o.hide_render and o.get('msfs_env_occluder'):
                hid.append(o); o.hide_render = True                      # v0.38: the environment occluder (drawn green otherwise)
            elif o.type == 'MESH' and not o.hide_render and o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials):
                hid.append(o); o.hide_render = True                      # invisible click spots (msfs_export: ASOBO_material_invisible)
        for m in bpy.data.materials:
            if not m.use_nodes or m.name.startswith(('M_Fleece', 'MX_', 'M_RWP_LensTex', 'M_RWP_LitTex')): continue
            p = next((nd for nd in m.node_tree.nodes if nd.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
            if p is None or p.inputs['Base Color'].is_linked: continue
            mats.append((p, tuple(p.inputs['Base Color'].default_value), p.inputs['Metallic'].default_value, p.inputs['Roughness'].default_value))
            c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0)
            p.inputs['Metallic'].default_value = m.metallic; p.inputs['Roughness'].default_value = max(m.roughness, 0.25)
        cd = bpy.data.cameras.new('_crCam'); cam = bpy.data.objects.new('_crCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 60
        for nm, kind, loc, en, size in (('_crL1', 'AREA', (0.0, 3.9, 3.45), 260, 1.2), ('_crL2', 'POINT', (0.0, 3.3, 3.1), 60, 0.4),
                                        ('_crL3', 'POINT', (0.0, 4.6, 2.9), 50, 0.4), ('_crL4', 'POINT', (0.75, 3.6, 2.6), 25, 0.3), ('_crL5', 'POINT', (-0.75, 3.6, 2.6), 25, 0.3)):
            ld = bpy.data.lights.new(nm, kind); ld.energy = en
            if kind == 'AREA': ld.size = size
            else: ld.shadow_soft_size = size
            lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo); tmp.append(lo)
        for k, L in enumerate(globals().get('LIGHTS', [])):              # v0.38: extra lights, e.g. inside the baggage compartment
            ld = bpy.data.lights.new('_crX%d' % k, L['kind']); ld.energy = L['energy']
            if L['kind'] == 'AREA': ld.size = L.get('size', 1.0)
            else: ld.shadow_soft_size = L.get('size', 0.3)
            lo = bpy.data.objects.new('_crX%d' % k, ld); lo.location = L['loc']; sc.collection.objects.link(lo); tmp.append(lo)
        sun = bpy.data.lights.new('_crSun', 'SUN'); sun.energy = 3.0; so = bpy.data.objects.new('_crSun', sun); so.rotation_euler = (math.radians(40), 0, math.radians(30))
        sc.collection.objects.link(so); tmp.append(so)
        sc.camera = cam; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
        keep['exp'] = sc.view_settings.exposure; sc.view_settings.exposure = globals().get('EXPOSURE', keep['exp'])   # v0.57: optional exposure
        try: sc.eevee.taa_render_samples = 16
        except Exception: pass
        f0 = sc.frame_current
        for c in CAMS:
            sc.frame_set(int(c.get('frame', f0)))                                   # v0.38: e.g. 100 = doors open
            if 'qpose' in c:                                                        # v0.40: quadrant lever poses {node: clip frame}
                exec(open(SCR+"\\_quadpose.py", encoding='utf-8').read(), {'QPOSE': c['qpose']})
            R = c['R']; s = c.get('scale', 1.0)
            X = Vector(R[0]); Y = -Vector(R[1]); Z = -Vector(R[2])
            M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C'])
            cam.matrix_world = M
            sc.render.resolution_x = int(c['W']*s); sc.render.resolution_y = int(c['H']*s)
            if 'ortho_w' in c: cd.type = 'ORTHO'; cd.ortho_scale = c['ortho_w']      # panel-normal orthographic views (W = ortho_w x ppm)
            else: cd.type = 'PERSP'; cd.angle = 2*math.atan(c['W']/2/c['f'])
            bpy.context.view_layer.update()
            sc.render.filepath = SCR+"\\_cr_%s.png" % c['name']
            bpy.ops.render.render(write_still=True); out['done'].append(c['name'])
        out['ok'] = True
    except Exception:
        out['ok'] = False; out['err'] = traceback.format_exc()[-3000:]
    finally:
        try: sc.frame_set(f0)
        except Exception: pass
        if any('qpose' in c for c in CAMS):
            try: exec(open(SCR+"\\_quadpose.py", encoding='utf-8').read(), {'QPOSE': {}})
            except Exception: pass
        if 'exp' in keep: sc.view_settings.exposure = keep['exp']
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['pct']; sc.render.filepath = keep['fp']; sc.render.image_settings.file_format = keep['fmt']
        for o in hid: o.hide_render = False
        for p, c, mt, rg in mats:
            p.inputs['Base Color'].default_value = c; p.inputs['Metallic'].default_value = mt; p.inputs['Roughness'].default_value = rg
        for o in tmp:
            d = o.data; bpy.data.objects.remove(o)
            if d and d.users == 0:
                (bpy.data.cameras if isinstance(d, bpy.types.Camera) else bpy.data.lights).remove(d)
        out['t'] = round(time.time()-t0, 1); json.dump(out, open(OUT, 'w'))
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)

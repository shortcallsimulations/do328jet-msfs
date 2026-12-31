# DO328JET - NIGHT render of the cockpit lighting (v0.43).  exec() with CAMS = [{'name', 'R' (rows: right, down, fwd), 'C', 'f', 'W', 'H'}],
# optional ILT_LEVEL {circuit: 0..1}, SPOTS [{'p': (x, y, z), 'aim': (x, y, z), 'w': watts, 'col': (r, g, b), 'size': deg, 'blend': 0..1}],
# LIT_KEEP (names of *_Lit objects left visible) from a bpy.app.timers callback; writes _nr_<name>.png + _nightrend_result.json.
# Integral-lit materials (msfs_export ILT) get their emission for the render only; every other lit twin is hidden unless kept; the
# day lights of _camrend are not used; world almost black.  Everything is restored afterwards.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_nightrend_result.json"
CAMS = globals().get('CAMS', []); SPOTS = globals().get('SPOTS', []); LIT_KEEP = set(globals().get('LIT_KEEP', []))
ILT_LEVEL = globals().get('ILT_LEVEL', {'OVERH': 0.46, 'INSTR': 0.46, 'PED': 0.46, 'STBY': 0.72})
ILT = {'M_OH_Paint': ('OVERH', 'Y'), 'M_OH_PaintGreen': ('OVERH', 'G'), 'M_OH_PaintBlue': ('OVERH', 'B'), 'M_OH_PaintRed': ('OVERH', 'R'),
       'M_MP_LabelW': ('INSTR', 'Y'), 'M_FGP_LegW': ('INSTR', 'W'), 'M_FGP_Paint': ('INSTR', 'W'), 'M_LC60_Paint': ('INSTR', 'W'),
       'M_CDH_Leg': ('INSTR', 'W'), 'M_DU_KeyLeg': ('INSTR', 'W'),
       'M_PedLabel': ('PED', 'W'), 'M_PedKeyLeg': ('PED', 'W'), 'M_PedKnobLine': ('PED', 'W'), 'M_CMP_CardInk': ('STBY', 'Y')}
ILT_COL = {'Y': (1.0, 0.72, 0.36), 'W': (1.0, 0.90, 0.74), 'G': (0.35, 1.0, 0.30), 'B': (0.30, 0.60, 1.0), 'R': (1.0, 0.18, 0.10)}
EMIS = globals().get('EMIS', 6.0)
LITC = {'M_OH_LitW': (1.0, 0.93, 0.80), 'M_OH_LitG': (0.25, 1.0, 0.30), 'M_OH_LitA': (1.0, 0.55, 0.05), 'M_OH_LitR': (1.0, 0.10, 0.08)}
def _run():
    out = {'done': [], 't': 0}; t0 = time.time(); sc = bpy.context.scene; tmp = []; hid = []; mats = []
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format, world=sc.world)
    try:
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and not o.hide_render: hid.append(o); o.hide_render = True
            elif o.type == 'MESH' and not o.hide_render and (o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_')) or 'Glass' in o.name
                                                             or 'Glazing' in o.name or o.get('msfs_env_occluder')
                                                             or (o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials))):
                hid.append(o); o.hide_render = True
            elif o.type == 'MESH' and not o.hide_render and (o.name.endswith('_Lit') or '_Lit_' in o.name or o.name.startswith('CAB_Lit')) and o.name not in LIT_KEEP:
                hid.append(o); o.hide_render = True
        for m in bpy.data.materials:
            if not m.use_nodes: continue
            p = next((nd for nd in m.node_tree.nodes if nd.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
            if p is None or p.inputs['Base Color'].is_linked: continue
            st = (tuple(p.inputs['Base Color'].default_value), p.inputs['Metallic'].default_value, p.inputs['Roughness'].default_value,
                  tuple(p.inputs['Emission Color'].default_value), p.inputs['Emission Strength'].default_value)
            mats.append((p, st))
            c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0)
            p.inputs['Metallic'].default_value = m.metallic; p.inputs['Roughness'].default_value = max(m.roughness, 0.25)
            p.inputs['Emission Strength'].default_value = 0.0
            if m.name in ILT:
                circ, col = ILT[m.name]; cc = ILT_COL[col]
                p.inputs['Emission Color'].default_value = (cc[0], cc[1], cc[2], 1.0)
                p.inputs['Emission Strength'].default_value = EMIS*ILT_LEVEL.get(circ, 0.0)
            elif m.name in LITC:
                cc = LITC[m.name]; p.inputs['Emission Color'].default_value = (cc[0], cc[1], cc[2], 1.0); p.inputs['Emission Strength'].default_value = 8.0
        w = bpy.data.worlds.new('_nrWorld'); w.use_nodes = True
        bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.004, 0.005, 0.008, 1); bg.inputs[1].default_value = 1.0
        sc.world = w
        cd = bpy.data.cameras.new('_nrCam'); cam = bpy.data.objects.new('_nrCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.02; cd.clip_end = 60
        for k, s in enumerate(SPOTS):
            ld = bpy.data.lights.new('_nrS%d' % k, 'SPOT'); ld.energy = s.get('w', 2.0); ld.color = s.get('col', (1.0, 0.8, 0.6))
            ld.spot_size = math.radians(s.get('size', 70)); ld.spot_blend = s.get('blend', 0.6); ld.shadow_soft_size = 0.01
            lo = bpy.data.objects.new('_nrS%d' % k, ld); sc.collection.objects.link(lo); tmp.append(lo)
            p0 = Vector(s['p']); d = (Vector(s['aim'])-p0).normalized()
            lo.location = p0; lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.camera = cam; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
        try: sc.eevee.taa_render_samples = 32
        except Exception: pass
        try: sc.view_settings.exposure = globals().get('EXPOSURE', 0.0)
        except Exception: pass
        for c in CAMS:
            R = c['R']; X = Vector(R[0]); Y = -Vector(R[1]); Z = -Vector(R[2])
            M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C'])
            cam.matrix_world = M; sc.render.resolution_x = int(c['W']); sc.render.resolution_y = int(c['H'])
            cd.type = 'PERSP'; cd.angle = 2*math.atan(c['W']/2/c['f']); bpy.context.view_layer.update()
            sc.render.filepath = SCR+"\\_nr_%s.png" % c['name']
            bpy.ops.render.render(write_still=True); out['done'].append(c['name'])
        out['ok'] = True
    except Exception:
        out['ok'] = False; out['err'] = traceback.format_exc()[-3000:]
    finally:
        sc.camera = keep['cam']; sc.render.engine = keep['eng']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['pct']; sc.render.filepath = keep['fp']; sc.render.image_settings.file_format = keep['fmt']
        sc.world = keep['world']
        try: sc.view_settings.exposure = 0.0
        except Exception: pass
        for o in hid: o.hide_render = False
        for p, st in mats:
            p.inputs['Base Color'].default_value = st[0]; p.inputs['Metallic'].default_value = st[1]; p.inputs['Roughness'].default_value = st[2]
            p.inputs['Emission Color'].default_value = st[3]; p.inputs['Emission Strength'].default_value = st[4]
        for o in tmp:
            d = o.data; bpy.data.objects.remove(o)
            if d and d.users == 0: (bpy.data.cameras if isinstance(d, bpy.types.Camera) else bpy.data.lights).remove(d)
        wn = bpy.data.worlds.get('_nrWorld')
        if wn: bpy.data.worlds.remove(wn)
        out['t'] = round(time.time()-t0, 1); json.dump(out, open(OUT, 'w'))
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)

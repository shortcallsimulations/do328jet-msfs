# DO328JET - crew seat v3 check renders (Eevee: the fleece shells need alpha clip).  exec() with VIEWS = [...] (names below) from a
# bpy.app.timers callback; writes _csr_<name>.png + _csrend_result.json.  Temporary camera / lights, restored afterwards.
import bpy, math, json, os, time, traceback
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"; OUT = SCR+r"\_csrend_result.json"
EYE = (0.436, 4.150, 3.000)
ALL = {  # name: (pos, yaw deg (+ = towards captain's left), pitch deg, fov deg, armrest state 'default'|'down'|'up', look-at target or None)
    'fwd':      (EYE, 0, -9.2, 91, 'default', None),
    'left':     (EYE, 80, -5, 91, 'default', None),
    'right':    (EYE, -45, -12, 91, 'default', None),
    'ped_up':   (EYE, -35, -40, 80, 'default', None),
    'ped_down': (EYE, -35, -40, 80, 'down', None),
    'fo_seat':  (EYE, -78, -28, 55, 'default', None),
    'ext_seat': ((-0.05, 3.25, 2.95), 0, 0, 55, 'default', (0.436, 4.02, 2.55)),
    'behind':   ((0.02, 4.80, 3.10), 0, 0, 80, 'default', (0.0, 3.70, 2.40)),
    'fo_close': ((-0.20, 3.55, 2.62), 0, 0, 50, 'default', (-0.436, 3.92, 2.32)),
}
VIEWS = globals().get('VIEWS', list(ALL))
RES = globals().get('RES', (1720, 720))
def _run():
    out = {'done': [], 't': 0}; t0 = time.time(); sc = bpy.context.scene; tmp = []
    keep = dict(cam=sc.camera, eng=sc.render.engine, rx=sc.render.resolution_x, ry=sc.render.resolution_y, pct=sc.render.resolution_percentage,
                fp=sc.render.filepath, fmt=sc.render.image_settings.file_format)
    hid = []; mats = []
    try:
        for o in bpy.data.objects:                                  # see-through windows: hide the glazing, cutters, references
            if o.type == 'MESH' and not o.hide_render and (o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_')) or
                    any(c.name in ('EXT_Glass',) for c in o.users_collection) or 'Glass' in o.name or 'Glazing' in o.name):
                hid.append(o); o.hide_render = True
        for m in bpy.data.materials:                                 # working materials keep their colour in diffuse_color only
            if not m.use_nodes or m.name.startswith(('M_Fleece', 'MX_')): continue
            p = next((nd for nd in m.node_tree.nodes if nd.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
            if p is None or p.inputs['Base Color'].is_linked: continue
            mats.append((p, tuple(p.inputs['Base Color'].default_value), p.inputs['Metallic'].default_value, p.inputs['Roughness'].default_value))
            c = m.diffuse_color; p.inputs['Base Color'].default_value = (c[0], c[1], c[2], 1.0)
            p.inputs['Metallic'].default_value = m.metallic; p.inputs['Roughness'].default_value = max(m.roughness, 0.25)
        cd = bpy.data.cameras.new('_csCam'); cam = bpy.data.objects.new('_csCam', cd); sc.collection.objects.link(cam); tmp.append(cam)
        cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.015; cd.clip_end = 60
        for nm, kind, loc, en, size in (('_csL1', 'AREA', (0.0, 3.9, 3.45), 260, 1.2), ('_csL2', 'POINT', (0.0, 3.3, 3.1), 60, 0.4),
                                        ('_csL3', 'POINT', (0.0, 4.6, 2.9), 50, 0.4)):
            ld = bpy.data.lights.new(nm, kind); ld.energy = en
            if kind == 'AREA': ld.size = size
            else: ld.shadow_soft_size = size
            lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo); tmp.append(lo)
        sun = bpy.data.lights.new('_csSun', 'SUN'); sun.energy = 3.0; so = bpy.data.objects.new('_csSun', sun); so.rotation_euler = (math.radians(40), 0, math.radians(30))
        sc.collection.objects.link(so); tmp.append(so)
        sc.camera = cam; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        try: sc.eevee.taa_render_samples = 24
        except Exception: pass
        arms = {o.name: o for o in bpy.data.objects if o.name.startswith('CKPT_SeatArm_')}
        for v in VIEWS:
            pos, yaw, pit, fov, st, tgt = ALL[v]
            for n, a in arms.items():
                up = (st == 'up') or (st == 'default' and n.endswith('_In'))
                a.rotation_euler.x = math.radians(-104.0) if up else 0.0
            cd.angle = math.radians(fov); cam.location = pos
            if tgt:
                d = Vector(tgt)-Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
            else:
                cam.rotation_euler = (math.radians(90+pit), 0.0, math.radians(180+yaw))
            bpy.context.view_layer.update()
            sc.render.filepath = SCR+"\\_csr_%s.png" % v
            bpy.ops.render.render(write_still=True); out['done'].append(v)
        for a in arms.values(): a.rotation_euler.x = 0.0
        out['ok'] = True
    except Exception:
        out['ok'] = False; out['err'] = traceback.format_exc()[-3000:]
    finally:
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

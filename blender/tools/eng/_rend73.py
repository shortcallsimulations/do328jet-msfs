# DO328JET v0.73 - engine pass review renders.  exec() with TAG (and optional ONLY = [name prefixes], FRAME, EEVEE) in globals;
# renders in a timer -> OUT\_rend_<TAG>.json.  LH engine axis x 3.556 / z 2.90, inlet highlight STA 7.146, fan STA 7.83, exit STA 10.30.
# EEVEE=True (default): temporary EEVEE + gradient sky/ground world + sun, and every Principled BSDF temporarily fed from the
# material's viewport diffuse_color / metallic / roughness (= what the MSFS exporter writes), so polished metal reads like PBR.
# Everything (engine, world, lights, node values, hidden objects) is restored in finally.
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\eng_v073"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'v73a'); FRAME = globals().get('FRAME', 0); EEVEE = globals().get('EEVEE', True)
def look(pos, tgt, roll=0.0):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); M = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    return M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
#        name           cam pos                target                 fov
V = [('fan_cu',        (3.25, 5.75, 2.70),   (3.556, 7.70, 2.92),   42.0),
     ('fan_head',      (3.556, 5.30, 2.90),  (3.556, 7.80, 2.90),   26.0),
     ('aa_front',      (9.0, -7.5, 2.10),    (3.556, 7.80, 2.95),   16.0),
     ('aa_hangar',     (-3.2, -4.2, 2.45),   (3.556, 7.60, 2.90),   15.0),
     ('aca_side',      (11.0, 2.5, 2.30),    (3.556, 8.20, 2.85),   22.0),
     ('inlet_side',    (5.40, 6.20, 2.95),   (3.556, 7.45, 2.90),   40.0),
     ('ba_cabin',      (1.15, 9.30, 2.95),   (3.556, 7.70, 2.80),   52.0),
     ('rear',          (3.80, 13.40, 2.70),  (3.556, 10.30, 2.85),  18.0),
     ('rear_cu',       (3.62, 11.30, 2.80),  (3.556, 10.20, 2.85),  38.0),
     ('side_full',     (8.5, 8.70, 2.85),    (3.556, 8.70, 2.85),   24.0),
     ('ag_view',       (5.15, 5.25, 2.35),   (3.556, 7.55, 2.86),   34.0),   # AirlineGeeks photo angle (front-outboard-low)
     ('louvre_cu',     (4.55, 6.95, 2.05),   (3.98, 7.50, 2.47),    30.0),   # lower outboard inlet cowl
     ('n1_view',       (3.45, 6.05, 2.60),   (3.556, 7.62, 2.99),   36.0),   # museum n1 photo angle (inside duct, from below)
     ('bolt_cu',       (3.68, 7.28, 2.96),   (3.556, 7.625, 2.90),  20.0),   # spinner nose bolt
     ('duct_top',      (3.556, 6.70, 2.62),  (3.556, 7.45, 3.24),   46.0),   # inner barrel top: lip joint row + splice strap
     ('rh_ag',         (-1.95, 5.25, 2.35),  (-3.556, 7.55, 2.86),  34.0)]   # RH engine, same angle from inboard
V += [('chin_side',    (9.50, 7.60, 2.45),   (3.556, 7.60, 2.45),   15.0),   # inlet from outboard, level: lower lip / chin profile
      ('chin_low',     (5.20, 5.60, 1.60),   (3.556, 7.50, 2.40),   30.0)]   # from ahead-below-outboard
V = globals().get('VIEWS') or V
JOBS = [dict(name='%s_%s' % (n, TAG), M=look(p, t), fov=math.radians(f)) for n, p, t, f in V]
ONLY = globals().get('ONLY')
if ONLY: JOBS = [j for j in JOBS if any(j['name'].startswith(o) for o in ONLY)]

def _eevee_setup(sc):
    k = dict(engine=sc.render.engine, world=sc.world, nodes=[], hidden=[], objs=[], datas=[])
    sc.render.engine = 'BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples = 48
    except Exception: pass
    try: sc.eevee.use_raytracing = True
    except Exception: pass
    W = bpy.data.worlds.new('_revWorld'); W.use_nodes = True; nt = W.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
    cr = nt.nodes.new('ShaderNodeValToRGB'); bg = nt.nodes.new('ShaderNodeBackground'); wo = nt.nodes.new('ShaderNodeOutputWorld')
    mr.inputs['From Min'].default_value = -1.0; mr.inputs['From Max'].default_value = 1.0
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], wo.inputs['Surface']); bg.inputs['Strength'].default_value = 1.0
    el = cr.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.05, 0.05, 0.05, 1); el[1].position = 1.0; el[1].color = (0.18, 0.32, 0.62, 1)
    for pos, col in ((0.47, (0.12, 0.115, 0.11, 1)), (0.5, (0.80, 0.83, 0.88, 1)), (0.62, (0.45, 0.58, 0.80, 1))):
        e = el.new(pos); e.color = col
    sc.world = W; k['datas'].append(('worlds', W))
    ld = bpy.data.lights.new('_revSun', 'SUN'); ld.energy = 4.0; ld.angle = math.radians(1.0)
    so = bpy.data.objects.new('_revSun', ld); sc.collection.objects.link(so)
    so.rotation_euler = Vector((-0.45, 0.55, -0.70)).to_track_quat('-Z', 'Y').to_euler()
    k['objs'].append(so); k['datas'].append(('lights', ld))
    for o in sc.objects:
        if ((o.type == 'LIGHT' and o is not so) or o.name in ('INT_EnvOccluder',)) and not o.hide_render:
            o.hide_render = True; k['hidden'].append(o.name)          # interior env occluder: green marker material, sits on the skin
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree): continue
        for b in m.node_tree.nodes:
            if b.type != 'BSDF_PRINCIPLED': continue
            ib, im, ir, ia = b.inputs['Base Color'], b.inputs['Metallic'], b.inputs['Roughness'], b.inputs['Alpha']
            k['nodes'].append((m.name, b.name, tuple(ib.default_value), im.default_value, ir.default_value, ia.default_value))
            if not ib.is_linked: ib.default_value = tuple(m.diffuse_color[:3])+(1.0,)
            if not im.is_linked: im.default_value = m.metallic
            if not ir.is_linked: ir.default_value = m.roughness
            if not ia.is_linked: ia.default_value = m.diffuse_color[3]
    return k

def _eevee_restore(sc, k):
    for mn, bn, base, met, rough, alpha in k['nodes']:
        b = bpy.data.materials[mn].node_tree.nodes[bn]
        b.inputs['Base Color'].default_value = base; b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough
        b.inputs['Alpha'].default_value = alpha
    for n in k['hidden']: bpy.data.objects[n].hide_render = False
    for o in k['objs']: bpy.data.objects.remove(o, do_unlink=True)
    sc.world = k['world']; sc.render.engine = k['engine']
    for coll, d in k['datas']: getattr(bpy.data, coll).remove(d)

def _run():
    out = {'done': []}; sc = bpy.context.scene; ek = None
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath,
                frame=sc.frame_current, ub=sc.render.use_border)
    cd = bpy.data.cameras.new('_rendCam'); cam = bpy.data.objects.new('_rendCam', cd); sc.collection.objects.link(cam)
    try:
        if EEVEE: ek = _eevee_setup(sc)
        cd.sensor_fit = 'HORIZONTAL'; sc.camera = cam; sc.render.resolution_percentage = 100; sc.render.use_border = False
        cd.clip_start = 0.01; cd.clip_end = 500.0
        sc.frame_set(FRAME)
        for j in JOBS:
            cam.matrix_world = j['M']; cd.angle = j['fov']
            sc.render.resolution_x, sc.render.resolution_y = 1400, 900
            sc.render.filepath = os.path.join(OUT, j['name']+'.png'); bpy.ops.render.render(write_still=True)
            out['done'].append(j['name'])
            json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        try:
            if ek: _eevee_restore(sc, ek)
        except Exception:
            import traceback; out['restore_err'] = traceback.format_exc()[-1500:]
        sc.camera = keep['cam']; sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']
        sc.render.resolution_percentage = keep['rp']; sc.render.filepath = keep['fp']; sc.render.use_border = keep['ub']
        sc.frame_set(keep['frame'])
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.cameras.remove(cd)
        out['finished'] = True
        json.dump(out, open(os.path.join(OUT, '_rend_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [j['name'] for j in JOBS], 'eevee': EEVEE}

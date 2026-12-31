# DO328JET v0.73 - head-on reflection test for the polished inlet lip (does the lip's lower half read as bright / brown / black bands
# like the airliners.net head-on photo?).  Temporary Cycles (CPU) render with a ground plane, a sun from ahead-above and a blue sky;
# every Principled BSDF is fed from the viewport diffuse / metallic / roughness (= what the exporter writes).  Everything is restored
# in finally.  exec() with TAG in globals -> OUT\_rendh_<TAG>.json.
import bpy, math, json, os
from mathutils import Matrix, Vector
OUT = r"C:\dev\do328jet\blender\review\eng_v073"; os.makedirs(OUT, exist_ok=True)
TAG = globals().get('TAG', 'h1'); ZG = globals().get('ZG', 0.52); SAMPLES = globals().get('SAMPLES', 48)
def look(pos, tgt):
    pos = Vector(pos); q = (Vector(tgt)-pos).to_track_quat('-Z', 'Y'); return Matrix.Translation(pos) @ q.to_matrix().to_4x4()
D = 60.0; EL = math.radians(0.35)
V = [('hon_L', (3.556, 7.146-D, 2.90-D*math.tan(EL)), (3.556, 7.30, 2.90), 1.55),
     ('hon_R', (-3.556, 7.146-D, 2.90-D*math.tan(EL)), (-3.556, 7.30, 2.90), 1.55)]
ONLY = globals().get('ONLY')
JOBS = [dict(name='%s_%s' % (n, TAG), M=look(p, t), fov=math.radians(f)) for n, p, t, f in V if not ONLY or any(n.startswith(o) for o in ONLY)]
def _run():
    out = {'done': []}; sc = bpy.context.scene
    keep = dict(cam=sc.camera, rx=sc.render.resolution_x, ry=sc.render.resolution_y, rp=sc.render.resolution_percentage, fp=sc.render.filepath,
                ub=sc.render.use_border, engine=sc.render.engine, world=sc.world, samples=sc.cycles.samples, dn=sc.cycles.use_denoising,
                dev=sc.cycles.device)
    made = []; datas = []; nodes = []; hidden = []
    try:
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
        W = bpy.data.worlds.new('_revWorldH'); W.use_nodes = True; nt = W.node_tree; nt.nodes.clear(); datas.append(('worlds', W))
        tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
        cr = nt.nodes.new('ShaderNodeValToRGB'); bg = nt.nodes.new('ShaderNodeBackground'); wo = nt.nodes.new('ShaderNodeOutputWorld')
        mr.inputs['From Min'].default_value = -1.0; mr.inputs['From Max'].default_value = 1.0
        nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], mr.inputs['Value'])
        nt.links.new(mr.outputs['Result'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], bg.inputs['Color'])
        nt.links.new(bg.outputs['Background'], wo.inputs['Surface']); bg.inputs['Strength'].default_value = 1.0
        el = cr.color_ramp.elements
        el[0].position = 0.0; el[0].color = (0.10, 0.09, 0.08, 1); el[1].position = 1.0; el[1].color = (0.10, 0.22, 0.55, 1)
        for pos, col in ((0.50, (0.70, 0.74, 0.80, 1)), (0.60, (0.35, 0.48, 0.75, 1))):
            e = el.new(pos); e.color = col
        sc.world = W
        # ground: brownish tarmac / grass, 400 m square
        gm = bpy.data.meshes.new('_revGround'); s = 200.0
        gm.from_pydata([(-s, -s, ZG), (s, -s, ZG), (s, s, ZG), (-s, s, ZG)], [], [(0, 1, 2, 3)]); datas.append(('meshes', gm))
        mat = bpy.data.materials.new('_revGroundMat'); mat.use_nodes = True; datas.append(('materials', mat))
        b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.16, 0.13, 0.10, 1); b.inputs['Roughness'].default_value = 0.9
        gm.materials.append(mat)
        go = bpy.data.objects.new('_revGround', gm); sc.collection.objects.link(go); made.append(go)
        ld = bpy.data.lights.new('_revSunH', 'SUN'); ld.energy = 4.5; ld.angle = math.radians(1.0); datas.append(('lights', ld))
        so = bpy.data.objects.new('_revSunH', ld); sc.collection.objects.link(so); made.append(so)
        so.rotation_euler = Vector((0.25, 0.65, -0.72)).to_track_quat('-Z', 'Y').to_euler()   # sun ahead-above, a little to the left
        for o in sc.objects:
            if ((o.type == 'LIGHT' and o is not so) or o.name in ('INT_EnvOccluder',)) and not o.hide_render:
                o.hide_render = True; hidden.append(o.name)
        for m in bpy.data.materials:
            if not (m.use_nodes and m.node_tree) or m is mat: continue
            for bb in m.node_tree.nodes:
                if bb.type != 'BSDF_PRINCIPLED': continue
                ib, im, ir, ia = bb.inputs['Base Color'], bb.inputs['Metallic'], bb.inputs['Roughness'], bb.inputs['Alpha']
                nodes.append((m.name, bb.name, tuple(ib.default_value), im.default_value, ir.default_value, ia.default_value))
                if not ib.is_linked: ib.default_value = tuple(m.diffuse_color[:3])+(1.0,)
                if not im.is_linked: im.default_value = m.metallic
                if not ir.is_linked: ir.default_value = m.roughness
                if not ia.is_linked: ia.default_value = m.diffuse_color[3]
        cd = bpy.data.cameras.new('_rendCamH'); cam = bpy.data.objects.new('_rendCamH', cd); sc.collection.objects.link(cam)
        made.append(cam); datas.append(('cameras', cd))
        cd.sensor_fit = 'HORIZONTAL'; sc.camera = cam; sc.render.resolution_percentage = 100; sc.render.use_border = False
        cd.clip_start = 1.0; cd.clip_end = 2000.0
        for j in JOBS:
            cam.matrix_world = j['M']; cd.angle = j['fov']
            sc.render.resolution_x, sc.render.resolution_y = 1000, 1000
            sc.render.filepath = os.path.join(OUT, j['name']+'.png'); bpy.ops.render.render(write_still=True)
            out['done'].append(j['name'])
            json.dump(out, open(os.path.join(OUT, '_rendh_%s.json' % TAG), 'w'), indent=1)
    except Exception:
        import traceback; out['err'] = traceback.format_exc()[-2000:]
    finally:
        try:
            for mn, bn, base, met, rough, alpha in nodes:
                bb = bpy.data.materials[mn].node_tree.nodes[bn]
                bb.inputs['Base Color'].default_value = base; bb.inputs['Metallic'].default_value = met
                bb.inputs['Roughness'].default_value = rough; bb.inputs['Alpha'].default_value = alpha
            for n in hidden: bpy.data.objects[n].hide_render = False
            sc.camera = keep['cam']
            for o in made: bpy.data.objects.remove(o, do_unlink=True)
            sc.world = keep['world']; sc.render.engine = keep['engine']
            sc.cycles.samples = keep['samples']; sc.cycles.use_denoising = keep['dn']; sc.cycles.device = keep['dev']
            for coll, d in datas: getattr(bpy.data, coll).remove(d)
            sc.render.resolution_x = keep['rx']; sc.render.resolution_y = keep['ry']; sc.render.resolution_percentage = keep['rp']
            sc.render.filepath = keep['fp']; sc.render.use_border = keep['ub']
        except Exception:
            import traceback; out['restore_err'] = traceback.format_exc()[-1500:]
        out['finished'] = True
        json.dump(out, open(os.path.join(OUT, '_rendh_%s.json' % TAG), 'w'), indent=1)
    return None
bpy.app.timers.register(_run, first_interval=0.3)
result = {'queued': [j['name'] for j in JOBS]}

# Mesh health sweep - evidence renders (BACKGROUND on the main, read only, nothing saved).
#   blender -b <main> --python mh_views.py -- <views.json> <out dir>
# view: {name, mode: 'backface' | 'zfight', objs: [names] (isolated: only these + optional 'ctx' objects render), ctx: [names],
#        center [x,y,z] (or framed on objs), radius, dir [x,y,z] (centre -> camera), fov, up}
#  backface: EEVEE, the target objects get a grey material whose BACK faces render RED (backface culling off) - on a single-sided
#            material the sim draws nothing there (hole / see-through) or lights it from the wrong side; context objects plain grey.
#  zfight:   Workbench, flat material colours, 1 sample, no AA: coincident faces of different colours show the speckle the sim flickers with.
import bpy, sys, os, json, math, time, traceback
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; VJ, OUT = a[:2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'renders': []}
try:
    sc.frame_set(0)
    V = json.load(open(VJ))
    cd = D.cameras.new('MHC'); cam = D.objects.new('MHC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.002; cd.clip_end = 500
    sun = D.objects.new('MHS', D.lights.new('MHS', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = (math.radians(40), 0, math.radians(30))
    w = D.worlds.new('MHW'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.66, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
    def mat_bf():
        m = D.materials.new('MH_BF'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        geo = nt.nodes.new('ShaderNodeNewGeometry'); mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        sk = lambda socks, n: [x for x in socks if x.name == n and x.type == 'RGBA'][0]
        sk(mix.inputs, 'A').default_value = (0.72, 0.72, 0.72, 1); sk(mix.inputs, 'B').default_value = (0.9, 0.05, 0.03, 1)
        nt.links.new(geo.outputs['Backfacing'], mix.inputs['Factor']); nt.links.new(sk(mix.outputs, 'Result'), b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.6; m.use_backface_culling = False; return m
    def mat_ctx():
        m = D.materials.new('MH_CTX'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.35, 0.37, 0.4, 1)
        b.inputs['Roughness'].default_value = 0.8; return m
    BF = mat_bf(); CTX = mat_ctx()
    ORIG = {}
    base_hide = {o.name: o.hide_render for o in D.objects}
    for v in V:
        t1 = time.time()
        objs = [D.objects[n] for n in v['objs'] if D.objects.get(n)]; ctx = [D.objects[n] for n in v.get('ctx', []) if D.objects.get(n)]
        show = set(o.name for o in objs + ctx)
        for o in D.objects:
            if o.type in ('MESH', 'CURVE'): o.hide_render = (o.name not in show) if v.get('isolate', True) else base_hide[o.name]
        if 'center' in v: ctr = Vector(v['center']); rad = v.get('radius', 0.3)
        else:
            pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
            mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
            ctr = (mn + mx) / 2; rad = max((mx - mn).length / 2, 0.02) * v.get('pad', 1.0)
        fov = math.radians(v.get('fov', 30)); dist = rad * 1.15 / math.sin(fov / 2)
        C = Vector(v['eye']) if 'eye' in v else ctr + Vector(v['dir']).normalized() * dist; cam.location = C
        cam.rotation_euler = (ctr - C).to_track_quat('-Z', 'Y').to_euler(); cd.angle = fov
        sc.render.resolution_x, sc.render.resolution_y = 900, 640; sc.render.resolution_percentage = 100
        if v['mode'] == 'backface':
            sc.render.engine = 'BLENDER_EEVEE'
            try: sc.eevee.taa_render_samples = 16
            except Exception: pass
            sc.world = w; sc.view_settings.view_transform = 'Standard'
            for o in objs + ctx:
                ORIG.setdefault(o.name, [s.material for s in o.material_slots])
                for s in o.material_slots: s.material = BF if o in objs else CTX
        else:
            sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
            sh.show_backface_culling = False; sh.show_xray = False; sh.show_cavity = False; sh.show_object_outline = False
            sc.display.render_aa = 'OFF'; sc.view_settings.view_transform = 'Standard'
            for o in objs + ctx:
                if o.name in ORIG:
                    for s, m in zip(o.material_slots, ORIG[o.name]): s.material = m
        sc.render.filepath = os.path.join(OUT, 'mh_%s.png' % v['name']); bpy.ops.render.render(write_still=True)
        for o in objs + ctx:
            if o.name in ORIG:
                for s, m in zip(o.material_slots, ORIG[o.name]): s.material = m
        R['renders'].append([v['name'], v['mode'], round(time.time() - t1, 1), [o.name for o in objs]])
        json.dump(R, open(os.path.join(OUT, '_mh_views.json'), 'w'), indent=1)
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S'); json.dump(R, open(os.path.join(OUT, '_mh_views.json'), 'w'), indent=1); print('MH_VIEWS', R.get('ok'))

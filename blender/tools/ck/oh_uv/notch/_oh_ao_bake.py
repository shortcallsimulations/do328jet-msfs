# Texture set 'OH': ambient-occlusion bake (Cycles, background, nothing saved) on the review copy after _oh_uv_build.py.
# Bake targets = copies of the overhead panels holding ONLY the set's TEX faces (UV_TEX); occluders = everything else in the cockpit
# (the panels' switch hardware, caps, knobs, toggles, guards, CB rows, console), with the TEX faces and the LTX lettering quads removed
# from the originals (no double surfaces, the transparent lettering quads would shade the plate) and click boxes / lit twins hidden.
# usage: blender -b <review.blend> --factory-startup --python _oh_ao_bake.py -- <out.png> [size=2048] [samples=64] [dist_mm=20]
import bpy, bmesh, sys, os, json, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; S = int(a[1]) if len(a) > 1 else 2048
SAMP = int(a[2]) if len(a) > 2 else 64; DIST = (float(a[3]) if len(a) > 3 else 20.0) / 1000.0
D = bpy.data; sc = bpy.context.scene; R = {'t0': time.strftime('%H:%M:%S'), 'size': S, 'samples': SAMP, 'dist_mm': DIST * 1000}
CTLP = a[4] if len(a) > 4 else r"C:\dev\do328jet\blender\tools\ck\oh_uv\_oh_uv_ctl.json"   # r2: optional 5th arg = ctl json
TEX = set(json.load(open(CTLP))['tex'])
try:
    sc.frame_set(0)
    for c in D.collections:
        if c.name.startswith('EXT'): c.hide_render = True
    for o in D.objects:
        if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_')) or o.name.endswith('_Lit') or '_Lit_' in o.name or 'Click' in o.name or o.name.startswith('INT_EnvOccluder'): o.hide_render = True
        if o.type == 'LIGHT': o.hide_render = True
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for dt in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                pr.compute_device_type = dt; pr.get_devices()
                gd = [d for d in pr.devices if d.type == dt]
                if gd:
                    for d in pr.devices: d.use = (d.type == dt)
                    sc.cycles.device = 'GPU'; R['device'] = dt + ' ' + ', '.join(d.name for d in gd); break
            except Exception: pass
    except Exception as ex: R['gpu_err'] = str(ex)
    R.setdefault('device', 'CPU')
    sc.cycles.samples = SAMP; sc.cycles.use_denoising = False
    sc.world = sc.world or D.worlds.new('W'); sc.world.light_settings.distance = DIST
    img = D.images.new('OH_AO_BAKE', S, S, alpha=False, float_buffer=False); img.generated_color = (1, 1, 1, 1)
    bm_mat = D.materials.new('_OH_AO_BAKE'); bm_mat.use_nodes = True; nt = bm_mat.node_tree
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'; nt.links.new(uvn.outputs['UV'], tn.inputs['Vector'])
    panels = sorted((o for o in D.objects if o.type == 'MESH' and o.get('tex_set') == 'OH'), key=lambda o: o.name)
    targets = []
    for o in panels:
        nm = [m.name if m else '' for m in o.data.materials]
        me2 = o.data.copy(); me2.name = '_AO_' + o.name
        bm = bmesh.new(); bm.from_mesh(me2)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if nm[f.material_index] not in TEX], context='FACES')
        bm.to_mesh(me2); bm.free()
        me2.materials.clear(); me2.materials.append(bm_mat)
        for p in me2.polygons: p.material_index = 0
        for l in [l for l in me2.uv_layers if l.name != 'UV_TEX']: me2.uv_layers.remove(l)
        me2.uv_layers['UV_TEX'].active = True; me2.uv_layers['UV_TEX'].active_render = True
        t = D.objects.new('_AO_' + o.name, me2); t.matrix_world = o.matrix_world.copy(); sc.collection.objects.link(t); targets.append(t)
        me = o.data
        if me.users > 1: o.data = me = me.copy()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if nm[f.material_index] in TEX or 'LTX' in nm[f.material_index]], context='FACES')
        bm.to_mesh(me); bm.free()
    for o in D.objects:
        if o.type == 'MESH' and o.data.materials and all(m is not None and 'LTX' in m.name for m in o.data.materials): o.hide_render = True
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for t in targets: t.select_set(True)
    bpy.context.view_layer.objects.active = targets[0]
    R['targets'] = len(targets)
    bpy.ops.object.bake(type='AO', margin=8, margin_type='EXTEND', use_clear=True)
    img.filepath_raw = OUT; img.file_format = 'PNG'; os.makedirs(os.path.dirname(OUT), exist_ok=True); img.save()
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('OH_AO_DONE', R.get('ok'), R.get('err', '')[-300:])

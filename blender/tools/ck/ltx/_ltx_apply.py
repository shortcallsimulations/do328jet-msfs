# LTX (lettering to texture) step 3, Blender: replace the mesh lettering listed in a plan (ltx_build.py) by one textured quad per label.
#   blender -b <main.blend> --python _ltx_apply.py -- review <out_dir> <plan.json>[,<plan2.json>...]      -> review copy + renders input
#   blender -b <main.blend> --python _ltx_apply.py -- apply_bg <new.blend> <plan.json>[,...]            -> saved next to the main file
# Per object: the faces of the plan's lettering materials are deleted (their count must equal the plan's), the quads are added with the
# material M_LTX_<TAG> (props tex_leg / tex_leg_emis / ilt = 'INSTR,W' for msfs_export: BLEND base-colour atlas, integral-lighting
# emissive mask), UVs in UV_TEX (created where missing).  Guard: object prop 'ltx'.
import bpy, bmesh, sys, os, json, time, traceback, hashlib
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; MODE, OUTP, PLANS = a[0], a[1], a[2].split(',')
TEXD = r"C:\dev\do328jet\blender\tex\ltx"
D = bpy.data; R = {'mode': MODE, 'plans': PLANS, 'objects': {}, 'warn': []}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def ltx_material(plan, name, ilt, lit=None, metal=None, rough=None):
    m = D.materials.get(name) or D.materials.new(name)
    m['tex_leg'] = plan['albd']; m['tex_leg_emis'] = plan['emis']; m['tex_rough'] = float(rough) if rough is not None else 0.5
    if metal is not None: m['tex_metal'] = float(metal)             # r3 (cap legends): dead-front metal, as msfs_export DEADFRONT_METAL
    elif 'tex_metal' in m.keys(): del m['tex_metal']
    if ilt: m['ilt'] = ilt
    elif 'ilt' in m.keys(): del m['ilt']
    if lit: m['lit'] = lit
    elif 'lit' in m.keys(): del m['lit']
    m.diffuse_color = (0.75, 0.75, 0.73, 1.0)
    m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], out.inputs[0])
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
    path = os.path.join(TEXD, plan['albd'].replace('.PNG', '.png'))
    if os.path.exists(path):
        im = D.images.load(path, check_existing=True); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Linear'
        nt.links.new(uvn.outputs['UV'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], p.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
    else: R['warn'].append('atlas image missing ' + path)
    p.inputs['Roughness'].default_value = 0.5; p.inputs['Metallic'].default_value = 0.0
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    try: m.blend_method = 'BLEND'
    except Exception: pass
    m.use_backface_culling = False
    return m
def apply_plan(plan):
    pm = plan.get('materials') or {'M_LTX_' + plan['tag']: {'ilt': 'INSTR,W'}}
    mats = {n: ltx_material(plan, n, v.get('ilt'), v.get('lit'), v.get('metal'), v.get('rough')) for n, v in pm.items()}; tot = 0
    for oname, e in plan['objects'].items():
        o = D.objects.get(oname)
        if o is None: raise RuntimeError('missing object ' + oname)
        if o.get('ltx'): raise RuntimeError('already converted: ' + oname)
        me = o.data
        if me.users > 1: o.data = me.copy(); me = o.data
        names = [x.name if x else '' for x in me.materials]; kill = {i for i, n in enumerate(names) if n in e['mats']}
        keep = set()                                                  # r2 (set CK): non-flat clusters kept as mesh, by dump-order index
        if 'keep_local' in e:
            dm = set(e['dump_mats']); order = [p.index for p in me.polygons if names[p.material_index] in dm]
            if len(order) != e['dump_faces']: raise RuntimeError('%s: %d dump faces, plan %d' % (oname, len(order), e['dump_faces']))
            keep = {order[i] for i in e['keep_local']}
        nk = sum(1 for p in me.polygons if p.material_index in kill and p.index not in keep)
        if nk != e['faces']: raise RuntimeError('%s: %d lettering faces, plan %d' % (oname, nk, e['faces']))
        need = sorted({q.get('mat', next(iter(mats))) for q in e['quads']})
        for n in need:
            if n not in [x.name if x else '' for x in me.materials]: me.materials.append(mats[n])
        slot = {n: [x.name if x else '' for x in me.materials].index(n) for n in need}
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in kill and f.index not in keep], context='FACES')
        uvl = bm.loops.layers.uv.get('UV_TEX') or bm.loops.layers.uv.new('UV_TEX')
        for q in e['quads']:
            vv = [bm.verts.new(Vector(c)) for c in q['corners']]; f = bm.faces.new(vv); f.material_index = slot[q.get('mat', need[0])]; f.smooth = False
            for lp, uv in zip(f.loops, q['uv']): lp[uvl].uv = uv
        bm.to_mesh(me); bm.free(); me.update()
        # drop the now unused lettering slots? kept (empty slots export nothing) - keeps material indices of other faces stable
        o['ltx'] = '%s %s' % (plan['tag'], time.strftime('%Y-%m-%d'))
        R['objects'][oname] = {'removed': nk, 'quads': len(e['quads']), 'kept_mesh': len(keep)}; tot += nk
    return tot
try:
    bpy.context.scene.frame_set(0); R['base_md5'] = md5(D.filepath)
    for pp in PLANS:
        plan = json.load(open(pp)); R.setdefault('removed', {})[plan['tag']] = apply_plan(plan)
    R['ok'] = True
    if MODE == 'review':
        os.makedirs(OUTP, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTP, 'DO328JET_review_ltx.blend'), copy=True)
    elif MODE == 'apply_bg':
        if os.path.normcase(os.path.dirname(OUTP)) != os.path.normcase(os.path.dirname(D.filepath)): raise RuntimeError('new file must sit next to the main file')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUTP); R['new_md5'] = md5(OUTP)
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
rj = os.path.join(OUTP, 'ltx_review.json') if MODE == 'review' else OUTP + '.json'
os.makedirs(os.path.dirname(rj), exist_ok=True); json.dump(R, open(rj, 'w'), indent=1); print('LTX_DONE', R.get('ok'), R.get('err', '')[-300:])

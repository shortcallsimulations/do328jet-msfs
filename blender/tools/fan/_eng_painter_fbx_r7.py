# ENGINE Painter meshes r7 (2026-11-14, fan-blade unwrap r1b / v1.70): tools/gbe/_set_painter_fbx.py + STACK SKIP.  The fan UVs are
# stacked (22 blades on blade 0, ENG_Fan_R on ENG_Fan_L), so only one copy may be textured / rasterised: the polygons listed in
# <skip.json> (ENG_Fan_L blades 1-21; 'all' of ENG_Fan_R) are left out of <SET>.fbx and get TEX False in the dump; in <SET>_occ.fbx
# they become plain occluders 'OCC_<name>_stack' (so the AO still sees every blade and both fans).
#   usage: blender -b <main.blend> --python _eng_painter_fbx_r7.py -- <out_dir> ENGINE <skip.json>
# ---- original header (tools/gbe/_set_painter_fbx.py) ----
# GEAR_BAYS / ENGINE Painter meshes (2026-11-13): generic version of tools/ck/fus_tex/v157/_fus157_dump_fbx.py for the gbe sets.
# Background on the gbe review copy (or main after the UV apply), nothing saved.  Objects = those tagged 'tex_set_uv' for <SET> by
# gbe_uv_build.py; frame 0 = gear DOWN, doors open (the gear is painted / baked as seen on the ground).  Writes:
#  <out>/<SET>_dump.npz  (loop triangles: world P, UV_TEX, material, TEX = exports with the set material)  -> cloud rasters
#  <out>/<SET>.fbx       (textured faces only, one material '<SET>', corner colour 'ID' from the original materials, custom normals)
#  <out>/<SET>_occ.fbx   (occluders: '<SET>_<name>_high' = identical copies of the textured faces, every other rendered exterior mesh
#                         'OCC_<name>' incl. the set objects' other faces, gear / doors in the same frame-0 pose; ENG_* only for ENGINE;
#                         for ENGINE the cowl doors / rods / oil door are left out - the core is painted as seen with the cowls open)
#   usage: blender -b <blend> --python _set_painter_fbx.py -- <out_dir> <SET>
import bpy, os, sys, json, ast, re, colorsys, numpy as np
from mathutils import Matrix
D = bpy.data
_a = sys.argv[sys.argv.index('--') + 1:]; OUTD = _a[0]; SETN = _a[1]; os.makedirs(OUTD, exist_ok=True)
SKJ = json.load(open(_a[2]))
def skip_polys(o):
    v = SKJ.get(o.name)
    if v is None: return set()
    if v == 'all': return set(range(len(o.data.polygons)))
    if o.name == 'ENG_Fan_L':
        lv = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', lv)
        import hashlib
        if len(o.data.polygons) != SKJ['L_polys'] or hashlib.md5(lv.tobytes()).hexdigest() != SKJ['L_lv_md5']: raise RuntimeError('ENG_Fan_L topology differs from the skip list')
    return set(v)
XF = {}
SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
def lit_dict(name):
    m = re.search(r'^' + name + r'\s*=\s*', SRC, re.M); i = m.end()
    if SRC[i] not in '{[(': raise RuntimeError(name)
    op = SRC[i]; cl = {'{': '}', '[': ']', '(': ')'}[op]; dep = 0; j = i; instr = None
    while True:
        c = SRC[j]
        if instr:
            if c == '\\': j += 1
            elif c == instr: instr = None
        elif c in '\'"': instr = c
        elif c == '#':
            j = SRC.index('\n', j); continue
        elif c == op: dep += 1
        elif c == cl:
            dep -= 1
            if dep == 0: break
        j += 1
    return ast.literal_eval(SRC[i:j + 1])
KEEP_NAMES = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'):
    KEEP_NAMES |= set(lit_dict(nm))
KEEP_NAMES |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP_NAMES or m.diffuse_color[3] < 0.999 or
                              any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
SKIP = set()
SET = sorted(o.name for o in D.objects if ('texture set %s (' % SETN) in str(o.get('tex_set_uv', '')))
if not SET: raise RuntimeError('no objects tagged for ' + SETN)
bpy.context.scene.frame_set(0)
srcs = [D.objects[n] for n in SET if n not in SKIP and D.objects.get(n) is not None and D.objects[n].type == 'MESH']
mats = sorted({(m.name if m else '') for o in srcs for m in o.data.materials})
IDC = {}
for i, mn in enumerate(mats):
    h = (i * 0.61803398875) % 1.0; v = 0.95 if i % 2 == 0 else 0.65; s = 0.85 if i % 3 else 0.55
    IDC[mn] = colorsys.hsv_to_rgb(h, s, v) + (1.0,)
P = []; UV = []; PART = []; MAT = []; TEX = []; rep = []
sc = D.scenes.new('_FUS_PAINTER'); fmat = D.materials.new(SETN)
for k, o in enumerate(srcs):
    src = o.data; names = [m.name if m else '' for m in src.materials] or ['']
    tsl = o.get('tex_slots'); tsl = None if tsl is None else set(tsl)
    slot_tex = [not tex_keep(m) and (tsl is None or (m is not None and m.name in tsl)) for m in (src.materials or [None])]
    if src.uv_layers.get('UV_TEX') is None: raise RuntimeError('no UV_TEX on ' + o.name)
    Mw = o.matrix_world.copy()
    if o.name in XF: Mw = XF[o.name] @ Mw
    Mn = Mw.to_3x3().inverted().transposed()
    src.calc_loop_triangles(); uvs = src.uv_layers['UV_TEX'].data; cn = src.corner_normals
    LT = list(src.loop_triangles)
    nt = len(LT); tv = np.empty(nt * 3, np.int64); src.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int64); src.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    tp = np.empty(nt, np.int64); src.loop_triangles.foreach_get('polygon_index', tp)
    mi = np.empty(len(src.polygons), np.int64); src.polygons.foreach_get('material_index', mi); tmi = np.clip(mi[tp], 0, len(names) - 1)
    co = np.empty(len(src.vertices) * 3); src.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(Mw); W = co @ M[:3, :3].T + M[:3, 3]
    uvd = np.empty(len(src.loops) * 2); uvs.foreach_get('uv', uvd); uvd = uvd.reshape(-1, 2)
    tx = np.array([slot_tex[i] for i in tmi], bool) if len(slot_tex) else np.ones(nt, bool)
    _sk = skip_polys(o)
    if _sk: tx &= ~np.isin(tp, np.array(sorted(_sk), np.int64))
    P.append(W[tv].astype(np.float32)); UV.append(uvd[tl].astype(np.float32)); PART.append(np.full(nt, k, np.int16))
    MAT.append(np.array([mats.index(names[i]) for i in tmi], np.int16)); TEX.append(tx)
    # Painter mesh: textured faces only
    sel = np.nonzero(tx)[0]
    flip = Mw.to_3x3().determinant() < 0
    order = (lambda seq: tuple(seq)[::-1]) if flip else (lambda seq: tuple(seq))
    used = sorted({int(v) for t in sel for v in tv[t]}); remap = {v: i for i, v in enumerate(used)}
    tm = D.meshes.new(SETN + '_' + o.name)
    tm.from_pydata([Mw @ src.vertices[v].co for v in used], [], [order([remap[int(v)] for v in tv[t]]) for t in sel]); tm.update()
    if len(tm.polygons) != len(sel): raise RuntimeError('%s: %d polys for %d tris' % (o.name, len(tm.polygons), len(sel)))
    tu = tm.uv_layers.new(name='UV_TEX'); tc = tm.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER'); cnl = []
    for pi, t in enumerate(sel):
        tpg = tm.polygons[pi]; c = IDC[names[tmi[t]]]; lt = LT[t]
        for j, li in enumerate(order(lt.loops)):
            tu.data[tpg.loop_start + j].uv = uvs[li].uv; tc.data[tpg.loop_start + j].color = c
            cnl.append(tuple((Mn @ cn[li].vector).normalized()))
        tpg.use_smooth = True
    tm.normals_split_custom_set(cnl); tm.materials.append(fmat)
    if len(sel):
        ob = D.objects.new(tm.name, tm); sc.collection.objects.link(ob)
    rep.append({'obj': SETN + '_' + o.name, 'src': o.name, 'closed_xf': o.name in XF, 'tris': nt, 'tex_tris': int(len(sel)), 'mirrored': bool(flip),
                'kept_mats': sorted({names[i] for i in set(tmi.tolist()) if not slot_tex[i]}), 'stack_skipped_polys': len(_sk)})
np.savez_compressed(os.path.join(OUTD, SETN + '_dump.npz'), P=np.concatenate(P), UV=np.concatenate(UV), PART=np.concatenate(PART),
                    MAT=np.concatenate(MAT), TEX=np.concatenate(TEX), names=np.array([o.name for o in srcs]), mats=np.array(mats))
for x in D.objects: x.select_set(False)
f = os.path.join(OUTD, SETN + '.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
J = {'main': D.filepath, 'closed_xf': sorted(XF), 'file': f, 'size': os.path.getsize(f), 'parts': rep, 'tris': sum(p['tris'] for p in rep),
     'tex_tris': sum(p['tex_tris'] for p in rep), 'skipped': sorted(SKIP), 'keep_names': len(KEEP_NAMES),
     'id_colours': {k: [round(c, 3) for c in v[:3]] for k, v in IDC.items()}}
json.dump(J, open(os.path.join(OUTD, SETN + '_fbx.json'), 'w'), indent=1)
result = {'ok': True, 'closed': len(XF), 'tris': J['tris'], 'tex_tris': J['tex_tris'], 'size': J['size'], 'n_parts': len(rep),
          'kept': {p['src']: p['kept_mats'] for p in rep if p['kept_mats']}}
print('SET_FBX_DONE', result)

# ---- occluders (same scene state: frame 0) ----
sc2 = D.scenes.new('_OCC'); omat = D.materials.new('OCC'); dg = bpy.context.evaluated_depsgraph_get(); nocc = 0; occ_tris = 0
SETS = set(SET)
def _add(name, vs, fs):
    global occ_tris
    if not fs: return
    nm = D.meshes.new(name); nm.from_pydata(vs, [], fs); nm.update(); nm.materials.append(omat)
    ob = D.objects.new(nm.name, nm); sc2.collection.objects.link(ob); occ_tris += len(nm.polygons)
for o in list(D.objects):
    if o.type not in ('MESH', 'CURVE') or o.hide_render or o.name.startswith(SETN + '_') or o.users_scene and bpy.context.scene not in o.users_scene: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols): continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): continue
    if SETN != 'ENGINE' and o.name.startswith('ENG_'): continue
    if SETN == 'ENGINE' and o.name.startswith(('NAC_CowlDoor', 'NAC_DoorL', 'NAC_DoorR', 'NAC_CowlRod', 'NAC_OilDoor')): continue   # core is seen with the cowls open
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); Mw = o.matrix_world.copy(); flip = Mw.to_3x3().determinant() < 0
    vs = [Mw @ v.co for v in me.vertices]
    if o.name in SETS:
        mats_ = list(me.materials) or [None]; tsl = o.get('tex_slots'); tsl = None if tsl is None else set(tsl)
        tex = [not tex_keep(m) and (tsl is None or (m is not None and m.name in tsl)) for m in mats_]
        hi, ke, st = [], [], []; _sk = skip_polys(o)
        if len(me.polygons) != len(o.data.polygons): raise RuntimeError(o.name + ': evaluated mesh differs (modifiers?)')
        for t in me.loop_triangles:
            fv = tuple(t.vertices)[::-1] if flip else tuple(t.vertices)
            if t.polygon_index in _sk: st.append(fv); continue
            (hi if tex[min(me.polygons[t.polygon_index].material_index, len(tex) - 1)] else ke).append(fv)
        oe.to_mesh_clear(); _add('%s_%s_high' % (SETN, o.name), vs, hi); _add('OCC_%s_keep' % o.name, vs, ke); _add('OCC_%s_stack' % o.name, vs, st)
    else:
        fs = [tuple(t.vertices)[::-1] if flip else tuple(t.vertices) for t in me.loop_triangles]
        oe.to_mesh_clear(); _add('OCC_%s' % o.name, vs, fs)
    nocc += 1
fo = os.path.join(OUTD, SETN + '_occ.fbx')
with bpy.context.temp_override(scene=sc2, view_layer=sc2.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=fo, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             bake_anim=False, path_mode='STRIP')
J['occ'] = {'file': fo, 'size': os.path.getsize(fo), 'objects': nocc, 'tris': occ_tris}
json.dump(J, open(os.path.join(OUTD, SETN + '_fbx.json'), 'w'), indent=1)
print('SET_OCC_DONE', J['occ'])

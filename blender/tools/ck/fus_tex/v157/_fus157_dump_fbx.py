# v1.57 Painter catch-up (2026-11-13, the author: fuselage Painter pass - straight lap joints + rivets near them): background on the main file
# (7e01e9af), nothing saved.  For the 60 FUSELAGE-set objects at frame 0:
#  1  cloud dump (npz): loop triangles (world P, UV_TEX, material, TEX = the face exports with the set material) -> skin raster r4
#  2  Painter mesh FUSELAGE_v157.fbx: as tools/ck/fus_tex/_fus_painter_fbx.py (one material 'FUSELAGE', corner colour 'ID', custom
#     normals, loop triangles) but ONLY the faces that export as MX_M_TEX_FUSELAGE: exporter tex_keep() materials (glass, seals, latch
#     bezels, door insides, sight glass ...) and gear-door slots outside 'tex_slots' are left out (their UVs are not painted).
#  tex_keep() is the exporter's own rule; its material tables are read from the repo msfs_export.py source (literal dicts).
#  r2: the MLG doors and the NLG rear doors are OPEN at frame 0 (gear down); they are put in the glTF rest pose (closed, as the sim shows
#  them and as the livery / door UVs were made) by door_closed_xf.json (rigid frame-0 -> rest transforms, fitted on the exported glTF,
#  residual < 3e-7 m).  Usage: blender -b <main> --python _fus157_dump_fbx.py -- <out_dir> <door_closed_xf.json>
import bpy, os, sys, json, ast, re, colorsys, numpy as np
from mathutils import Matrix
D = bpy.data
_a = sys.argv[sys.argv.index('--') + 1:]; OUTD = _a[0]; os.makedirs(OUTD, exist_ok=True)
XF = {k: Matrix(v) for k, v in json.load(open(_a[1])).items()}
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
SET = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
SKIP = {'DOOR_MainRails_L'}
bpy.context.scene.frame_set(0)
srcs = [D.objects[n] for n in SET if n not in SKIP and D.objects.get(n) is not None and D.objects[n].type == 'MESH']
mats = sorted({(m.name if m else '') for o in srcs for m in o.data.materials})
IDC = {}
for i, mn in enumerate(mats):
    h = (i * 0.61803398875) % 1.0; v = 0.95 if i % 2 == 0 else 0.65; s = 0.85 if i % 3 else 0.55
    IDC[mn] = colorsys.hsv_to_rgb(h, s, v) + (1.0,)
P = []; UV = []; PART = []; MAT = []; TEX = []; rep = []
sc = D.scenes.new('_FUS_PAINTER'); fmat = D.materials.new('FUSELAGE')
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
    P.append(W[tv].astype(np.float32)); UV.append(uvd[tl].astype(np.float32)); PART.append(np.full(nt, k, np.int16))
    MAT.append(np.array([mats.index(names[i]) for i in tmi], np.int16)); TEX.append(tx)
    # Painter mesh: textured faces only
    sel = np.nonzero(tx)[0]
    flip = Mw.to_3x3().determinant() < 0
    order = (lambda seq: tuple(seq)[::-1]) if flip else (lambda seq: tuple(seq))
    used = sorted({int(v) for t in sel for v in tv[t]}); remap = {v: i for i, v in enumerate(used)}
    tm = D.meshes.new('FUS_' + o.name)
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
    rep.append({'obj': 'FUS_' + o.name, 'src': o.name, 'closed_xf': o.name in XF, 'tris': nt, 'tex_tris': int(len(sel)), 'mirrored': bool(flip),
                'kept_mats': sorted({names[i] for i in set(tmi.tolist()) if not slot_tex[i]})})
np.savez_compressed(os.path.join(OUTD, 'fus_dump_v157.npz'), P=np.concatenate(P), UV=np.concatenate(UV), PART=np.concatenate(PART),
                    MAT=np.concatenate(MAT), TEX=np.concatenate(TEX), names=np.array([o.name for o in srcs]), mats=np.array(mats))
for x in D.objects: x.select_set(False)
f = os.path.join(OUTD, 'FUSELAGE_v157.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
J = {'main': D.filepath, 'closed_xf': sorted(XF), 'file': f, 'size': os.path.getsize(f), 'parts': rep, 'tris': sum(p['tris'] for p in rep),
     'tex_tris': sum(p['tex_tris'] for p in rep), 'skipped': sorted(SKIP), 'keep_names': len(KEEP_NAMES),
     'id_colours': {k: [round(c, 3) for c in v[:3]] for k, v in IDC.items()}}
json.dump(J, open(os.path.join(OUTD, 'FUSELAGE_v157_fbx.json'), 'w'), indent=1)
result = {'ok': True, 'closed': len(XF), 'tris': J['tris'], 'tex_tris': J['tex_tris'], 'size': J['size'], 'n_parts': len(rep),
          'kept': {p['src']: p['kept_mats'] for p in rep if p['kept_mats']}}
print('FUS157_DONE', result)

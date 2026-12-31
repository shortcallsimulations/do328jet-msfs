# GSE Painter meshes + cloud dump (2026-11-24), from the GSE UV review copy (nothing saved).  As tools/gbe/_set_painter_fbx.py, plus:
#  - corner normals and, for the hose / cable tube faces, HX = (turns around the tube 0..1, metres along the centreline) per corner, so the
#    cloud painter can draw the spiral wear strip in 3D-consistent tube coordinates;
#  - occluders = a ground plane under each cart (the carts park anywhere: no airframe in the AO).
# r2 (2026-11-24): everything in WORLD space at frame 0 (r1 wrote the carts in their local space: GPU / ACU / ASU all sat on the origin,
#     overlapping each other, under world-space ground planes -> 28 % black AO).  Positions x matrix_world, corner normals x its
#     inverse transpose; a mirrored matrix (det < 0) is refused.
#   blender -b <gse review.blend> --python gse_painter_fbx.py -- <out_dir>
import bpy, os, sys, json, ast, re, colorsys, numpy as np
from mathutils import Vector
D = bpy.data
OUTD = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUTD, exist_ok=True); SETN = 'GSE'
TUBES = {'GSE_ACU_Hose': ('M_GSE_Hose', 14), 'GSE_ASU_Hose': ('M_GSE_Dark', 12), 'GSE_GPU_Cable': ('M_GSE_Cable', 10)}
SRC = open(r"C:\dev\do328jet\blender\msfs_export.py", encoding='utf-8').read()
def lit_dict(name):
    m = re.search(r'^' + name + r'\s*=\s*', SRC, re.M); i = m.end(); op = SRC[i]; cl = {'{': '}', '[': ']', '(': ')'}[op]; dep = 0; j = i; instr = None
    while True:
        c = SRC[j]
        if instr:
            if c == '\\': j += 1
            elif c == instr: instr = None
        elif c in '\'"': instr = c
        elif c == '#': j = SRC.index('\n', j); continue
        elif c == op: dep += 1
        elif c == cl:
            dep -= 1
            if dep == 0: break
        j += 1
    return ast.literal_eval(SRC[i:j + 1])
KEEP_NAMES = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'): KEEP_NAMES |= set(lit_dict(nm))
KEEP_NAMES |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP_NAMES or m.diffuse_color[3] < 0.999 or
                              any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
SET = sorted(o.name for o in D.objects if ('texture set %s (' % SETN) in str(o.get('tex_set_uv', '')))
if len(SET) != 6: raise RuntimeError('GSE objects tagged: %r' % SET)
bpy.context.scene.frame_set(0)
srcs = [D.objects[n] for n in SET]
mats = sorted({(m.name if m else '') for o in srcs for m in o.data.materials})
IDC = {}
for i, mn in enumerate(mats):
    h = (i * 0.61803398875) % 1.0; v = 0.95 if i % 2 == 0 else 0.65; s = 0.85 if i % 3 else 0.55
    IDC[mn] = colorsys.hsv_to_rgb(h, s, v) + (1.0,)
P = []; NRM = []; UV = []; HX = []; PART = []; MAT = []; TEX = []; rep = []; MWD = {}
sc = D.scenes.new('_GSE_PAINTER'); fmat = D.materials.new(SETN)
for k, o in enumerate(srcs):
    src = o.data; names = [m.name if m else '' for m in src.materials] or ['']
    slot_tex = [not tex_keep(m) for m in (src.materials or [None])]
    src.calc_loop_triangles(); uvs = src.uv_layers['UV_TEX'].data; cn = src.corner_normals; LT = list(src.loop_triangles)
    nt = len(LT); tv = np.empty(nt * 3, np.int64); src.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    tl = np.empty(nt * 3, np.int64); src.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
    tp = np.empty(nt, np.int64); src.loop_triangles.foreach_get('polygon_index', tp)
    mi = np.empty(len(src.polygons), np.int64); src.polygons.foreach_get('material_index', mi); tmi = np.clip(mi[tp], 0, len(names) - 1)
    MW = np.array(o.matrix_world, np.float64); L3 = MW[:3, :3]
    if np.linalg.det(L3) <= 0: raise RuntimeError('%s: mirrored / degenerate matrix_world' % o.name)
    NM = np.linalg.inv(L3).T
    co = np.empty(len(src.vertices) * 3); src.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ L3.T + MW[:3, 3]
    cnv = np.empty(len(src.loops) * 3); cn.foreach_get('vector', cnv); cnv = cnv.reshape(-1, 3) @ NM.T
    cnv /= np.maximum(np.linalg.norm(cnv, axis=1), 1e-12)[:, None]
    MWD[o.name] = {'loc': [round(float(x), 4) for x in MW[:3, 3]], 'identity3': bool(np.allclose(L3, np.eye(3), atol=1e-6))}
    uvd = np.empty(len(src.loops) * 2); uvs.foreach_get('uv', uvd); uvd = uvd.reshape(-1, 2)
    hx = np.full((nt, 3, 2), -1.0)
    if o.name in TUBES:
        tm, seg = TUBES[o.name]; tmi_ = names.index(tm)
        vs = sorted({int(v) for t in range(nt) if tmi[t] == tmi_ for v in tv[t]}); v0 = vs[0]; nr = len(vs) // seg
        C = co[v0:v0 + nr * seg].reshape(nr, seg, 3); cen = C.mean(1)
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(cen, axis=0), axis=1))])
        for t in range(nt):
            if tmi[t] != tmi_: continue
            ii, kk = np.divmod(tv[t] - v0, seg); kk = kk.astype(float)
            if kk.max() - kk.min() > seg / 2: kk[kk < seg / 2] += seg
            hx[t, :, 0] = kk / seg; hx[t, :, 1] = s[ii]
    tx = np.array([slot_tex[i] for i in tmi], bool)
    P.append(co[tv].astype(np.float32)); NRM.append(cnv[tl].astype(np.float32)); UV.append(uvd[tl].astype(np.float32)); HX.append(hx.astype(np.float32))
    PART.append(np.full(nt, k, np.int16)); MAT.append(np.array([mats.index(names[i]) for i in tmi], np.int16)); TEX.append(tx)
    sel = np.nonzero(tx)[0]
    used = sorted({int(v) for t in sel for v in tv[t]}); remap = {v: i for i, v in enumerate(used)}
    tmsh = D.meshes.new(SETN + '_' + o.name)
    tmsh.from_pydata([tuple(co[v]) for v in used], [], [tuple(remap[int(v)] for v in tv[t]) for t in sel]); tmsh.update()
    tu = tmsh.uv_layers.new(name='UV_TEX'); tc = tmsh.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER'); cnl = []
    for pi, t in enumerate(sel):
        tpg = tmsh.polygons[pi]; c = IDC[names[tmi[t]]]
        for j, li in enumerate(LT[t].loops):
            tu.data[tpg.loop_start + j].uv = uvs[li].uv; tc.data[tpg.loop_start + j].color = c; cnl.append(tuple(cnv[li]))
        tpg.use_smooth = True
    tmsh.normals_split_custom_set(cnl); tmsh.materials.append(fmat)
    ob = D.objects.new(tmsh.name, tmsh); sc.collection.objects.link(ob)
    rep.append({'obj': ob.name, 'tris': nt, 'tex_tris': int(len(sel)), 'kept': sorted({names[i] for i in set(tmi.tolist()) if not slot_tex[i]})})
np.savez_compressed(os.path.join(OUTD, SETN + '_dump.npz'), P=np.concatenate(P), N=np.concatenate(NRM), UV=np.concatenate(UV), HX=np.concatenate(HX),
                    PART=np.concatenate(PART), MAT=np.concatenate(MAT), TEX=np.concatenate(TEX), names=np.array(SET), mats=np.array(mats))
f = os.path.join(OUTD, SETN + '.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
# occluders: a ground plane under each cart (3 m margin), 1 mm below its lowest point
sc2 = D.scenes.new('_GSE_OCC'); omat = D.materials.new('OCC'); occ = []
for base in ('GSE_GPU', 'GSE_ACU', 'GSE_ASU'):
    grp = [D.objects[n] for n in SET if n.startswith(base)]
    pts = [o.matrix_world @ Vector(b) for o in grp for b in o.bound_box]
    x0 = min(p.x for p in pts) - 3; x1 = max(p.x for p in pts) + 3; y0 = min(p.y for p in pts) - 3; y1 = max(p.y for p in pts) + 3; z = min(p.z for p in pts) - 0.001
    m = D.meshes.new('OCC_ground_' + base); m.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); m.update(); m.materials.append(omat)
    ob = D.objects.new(m.name, m); sc2.collection.objects.link(ob); occ.append({'cart': base, 'z': round(z, 4), 'x': [round(x0, 2), round(x1, 2)], 'y': [round(y0, 2), round(y1, 2)]})
f2 = os.path.join(OUTD, SETN + '_occ.fbx')
with bpy.context.temp_override(scene=sc2, view_layer=sc2.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f2, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', bake_anim=False, path_mode='STRIP')
J = {'src': D.filepath, 'fbx': f, 'fbx_size': os.path.getsize(f), 'occ': f2, 'grounds': occ, 'parts': rep, 'matrix_world': MWD, 'tris': sum(p['tris'] for p in rep),
     'tex_tris': sum(p['tex_tris'] for p in rep), 'id_colours': {k: [round(c, 3) for c in v[:3]] for k, v in IDC.items()}, 'mats': mats}
json.dump(J, open(os.path.join(OUTD, SETN + '_fbx.json'), 'w'), indent=1); print('GSE_FBX_DONE', J['tris'], J['tex_tris'])

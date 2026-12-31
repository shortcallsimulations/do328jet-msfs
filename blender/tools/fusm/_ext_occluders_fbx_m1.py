# m1 (2026-11-13, FUSELAGE Painter master): = _ext_occluders_fbx_v157.py run on the current main, minus the v1.60 registration plates.
# High-poly scene for the FUSELAGE AO bake with occluders - v157 (2026-11-13) = tools/ck/fus_tex/_ext_occluders_fbx.py v3 with:
#  - the 10 gear doors (now FUSELAGE-set members) included as FUS_<name>_high in their CLOSED pose (door_closed_xf.json, the same
#    transforms as the low-poly FUSELAGE_v157.fbx); the rest of the gear (MLG_* / NLG_* legs, wheels, bays) and ENG_* still left out
#  - FUSELAGE-set objects: only the faces that export with the set material (same filter as _fus157_dump_fbx.py) go into
#    FUS_<name>_high, so every low-poly triangle has its identical high copy; their other faces (glass, seals, door insides, latch
#    bezels ...) become OCC_<name>_keep (shade only)
#   usage: blender -b <main.blend> --python _ext_occluders_fbx_v157.py -- <out.fbx> <door_closed_xf.json>
import bpy, sys, os, json, ast, re
from mathutils import Matrix
_a = sys.argv[sys.argv.index('--') + 1:]; OUTF = _a[0]; XF = {k: Matrix(v) for k, v in json.load(open(_a[1])).items()}
D = bpy.data; sc0 = bpy.context.scene; sc0.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']) - {'DOOR_MainRails_L'}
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
KEEP = set()
for nm in ('GLASS_OVR', 'GLASS_PBR', 'GAUGE_MAT', 'REG_MAT', 'ILT'): KEEP |= set(lit_dict(nm))
KEEP |= set(re.findall(r"^GLASS_OVR\['([^']+)'\]\s*=", SRC, re.M))
def tex_keep(m):
    return m is not None and (m.name in KEEP or m.diffuse_color[3] < 0.999 or any(k in m.keys() for k in ('ilt', 'lit', 'tex_base', 'tex_emis', 'tex_leg', 'fleece_tex', 'tex_keep')))
sc = D.scenes.new('_OCC'); mat = D.materials.new('OCC'); parts = []; tris = 0; skipped = []; nhigh = 0
def add(name, vs, fs):
    global tris
    if not fs: return
    nm = D.meshes.new(name); nm.from_pydata(vs, [], fs); nm.update(); nm.materials.append(mat)
    ob = D.objects.new(nm.name, nm); sc.collection.objects.link(ob); tris += len(nm.polygons)
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols): continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): continue
    if o.name.startswith('REG_') or o.get('msfs_registration'): skipped.append(o.name); continue        # m1: registration plates (decals 4 mm off the skin) do not shade
    if o.name not in SET and o.name.startswith(('MLG_', 'NLG_', 'ENG_')): skipped.append(o.name); continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); Mw = o.matrix_world.copy()
    if o.name in XF: Mw = XF[o.name] @ Mw
    flip = Mw.to_3x3().determinant() < 0
    vs = [Mw @ v.co for v in me.vertices]
    if o.name in SET:
        mats = list(me.materials) or [None]; tsl = o.get('tex_slots'); tsl = None if tsl is None else set(tsl)
        tex = [not tex_keep(m) and (tsl is None or (m is not None and m.name in tsl)) for m in mats]
        hi, ke = [], []
        for t in me.loop_triangles:
            f = tuple(t.vertices)[::-1] if flip else tuple(t.vertices)
            (hi if tex[min(me.polygons[t.polygon_index].material_index, len(tex) - 1)] else ke).append(f)
        oe.to_mesh_clear(); add('FUS_%s_high' % o.name, vs, hi); add('OCC_%s_keep' % o.name, vs, ke); nhigh += 1 if hi else 0
    else:
        fs = [tuple(t.vertices)[::-1] if flip else tuple(t.vertices) for t in me.loop_triangles]
        oe.to_mesh_clear(); add('OCC_%s' % o.name, vs, fs)
    parts.append(o.name)
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=OUTF, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             bake_anim=False, path_mode='STRIP')
json.dump({'file': OUTF, 'fus_high': nhigh, 'fus_missing': sorted(SET - set(parts)), 'size': os.path.getsize(OUTF), 'parts': len(parts), 'tris': tris,
           'closed_xf': sorted(XF), 'names': parts, 'skipped': skipped}, open(OUTF + '.json', 'w'), indent=1)
print('OCC_FBX_DONE', OUTF, len(parts), tris)

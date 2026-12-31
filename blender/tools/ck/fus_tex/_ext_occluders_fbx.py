# High-poly scene for the FUSELAGE ambient-occlusion bake with occluders (2026-10-21, v2): every rendered EXTERIOR mesh (EXT_* collections)
# at frame 0, world transform baked in, one FBX.  v2: triangles = the mesh's loop triangles (exactly as _fus_painter_fbx.py writes the
# low-poly FUSELAGE parts, so the primary rays land on identical surfaces), window glass INCLUDED (closes the window openings so the
# skin round the frames does not see into the cabin), landing gear (MLG_* / NLG_*, gear down + doors open at frame 0) and engine
# internals (ENG_*) LEFT OUT.  Not: cutters / bake sources / reference / blueprint / livery / env occluder.  Nothing saved.
# v3: the FUSELAGE-set objects are named 'FUS_<name>_high' (= the low-poly part 'FUS_<name>' + '_high') so Painter can match the
# primary rays BY MESH NAME (each low part lands on its own identical copy, never on the fairing / skin next to it); all other
# occluders are 'OCC_<name>' (no low-poly partner: they only shade, through the 'Always' secondary rays).
#   usage: blender -b <main.blend> --python _ext_occluders_fbx.py -- <out.fbx>
import bpy, sys, os, json
OUTF = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; sc0 = bpy.context.scene; sc0.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
SET = set(json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']) - {'DOOR_MainRails_L'}
sc = D.scenes.new('_OCC'); mat = D.materials.new('OCC'); parts = []; tris = 0; skipped = []
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    cols = [c.name for c in o.users_collection]
    if not any(c.startswith('EXT_') for c in cols): continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_')) or o.get('msfs_env_occluder'): continue
    if o.name.startswith(('MLG_', 'NLG_', 'ENG_')): skipped.append(o.name); continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); Mw = o.matrix_world.copy(); flip = Mw.to_3x3().determinant() < 0
    vs = [Mw @ v.co for v in me.vertices]
    fs = [tuple(t.vertices)[::-1] if flip else tuple(t.vertices) for t in me.loop_triangles]
    oe.to_mesh_clear()
    nm = D.meshes.new(('FUS_%s_high' if o.name in SET else 'OCC_%s') % o.name); nm.from_pydata(vs, [], fs); nm.update(); nm.materials.append(mat)
    ob = D.objects.new(nm.name, nm); sc.collection.objects.link(ob); parts.append(o.name); tris += len(nm.polygons)
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=OUTF, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             bake_anim=False, path_mode='STRIP')
nset = sum(1 for n in parts if n in SET)
json.dump({'file': OUTF, 'fus_high': nset, 'fus_missing': sorted(SET - set(parts)), 'size': os.path.getsize(OUTF), 'parts': len(parts), 'tris': tris, 'names': parts, 'skipped': skipped},
          open(OUTF + '.json', 'w'), indent=1)
print('OCC_FBX_DONE', OUTF, len(parts), tris)

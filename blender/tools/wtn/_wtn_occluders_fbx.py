# High-poly scene for the AO bake of the texture sets WINGS / TAIL / NACELLES with the exterior as occluders (as
# tools/ck/fus_tex/_ext_occluders_fbx.py v3): every rendered EXTERIOR mesh at frame 0, transform baked in, loop triangles, glass included;
# the set's own objects named '<P>_<name>_high' (match by mesh name with the low-poly '<P>_<name>'), everything else 'OCC_<name>' (shade
# only).  Landing gear (MLG_ / NLG_) left out (down at frame 0); engine internals ENG_ left out except for NACELLES (they sit inside it).
#   usage: blender -b <main.blend> --python _wtn_occluders_fbx.py -- <out_dir> <SET> [<SET> ...]
import bpy, sys, os, json
a = sys.argv[sys.argv.index('--') + 1:]; OUTD = a[0]; SETS = a[1:]; os.makedirs(OUTD, exist_ok=True)
PFX = {'WINGS': 'WNG', 'TAIL': 'TAIL', 'NACELLES': 'NAC'}
D = bpy.data; sc0 = bpy.context.scene; sc0.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
ALL = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
geo = {}
for o in D.objects:
    if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
    if not any(c.name.startswith('EXT_') for c in o.users_collection): continue
    if o.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'MLG_', 'NLG_')) or o.get('msfs_env_occluder'): continue
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: continue
    if me is None or len(me.polygons) == 0: oe.to_mesh_clear(); continue
    me.calc_loop_triangles(); Mw = o.matrix_world.copy(); flip = Mw.to_3x3().determinant() < 0
    geo[o.name] = ([Mw @ v.co for v in me.vertices], [tuple(t.vertices)[::-1] if flip else tuple(t.vertices) for t in me.loop_triangles])
    oe.to_mesh_clear()
for S in SETS:
    SET = set(ALL[S]['objects']); sc = D.scenes.new('_OCC_' + S); mat = D.materials.new('OCC_' + S); parts = []; tris = 0
    for n, (vs, fs) in geo.items():
        if n.startswith('ENG_') and S != 'NACELLES': continue
        nm = D.meshes.new(('%s_%s_high' % (PFX[S], n)) if n in SET else 'OCC_%s' % n); nm.from_pydata(vs, [], fs); nm.update(); nm.materials.append(mat)
        ob = D.objects.new(nm.name, nm); sc.collection.objects.link(ob); parts.append(n); tris += len(nm.polygons)
    f = os.path.join(OUTD, 'OCC_%s.fbx' % S)
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                                 bake_anim=False, path_mode='STRIP')
    json.dump({'file': f, 'set_high': sum(1 for n in parts if n in SET), 'set_missing': sorted(SET - set(parts)), 'size': os.path.getsize(f),
               'parts': len(parts), 'tris': tris}, open(f + '.json', 'w'), indent=1)
    print('WTN_OCC_DONE', f, len(parts), tris)

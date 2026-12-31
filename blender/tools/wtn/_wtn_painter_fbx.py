# Painter low-poly meshes for the texture sets WINGS / TAIL / NACELLES (4K, UV map 'UV_TEX' from v1.08; background on the main file,
# nothing saved) - as tools/ck/fus_tex/_fus_painter_fbx.py: the set's objects at their frame-0 world positions (transform baked in),
# ALL faces, one material named after the set (= one Painter texture set), face-corner colour 'ID' from the original materials (fixed
# palette, json legend), loop triangles with the model's corner normals as custom normals.  Part names '<P>_<object>' (P = WNG / TAIL / NAC).
#   usage: blender -b <main.blend> --python _wtn_painter_fbx.py -- <out_dir> <SET> [<SET> ...]
import bpy, os, sys, json, colorsys
a = sys.argv[sys.argv.index('--') + 1:]; OUTD = a[0]; SETS = a[1:]; os.makedirs(OUTD, exist_ok=True)
PFX = {'WINGS': 'WNG', 'TAIL': 'TAIL', 'NACELLES': 'NAC'}
D = bpy.data; bpy.context.scene.frame_set(0)
ALL = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
for S in SETS:
    srcs = [D.objects[n] for n in ALL[S]['objects'] if D.objects.get(n) is not None and D.objects[n].type == 'MESH']
    mats = sorted({(m.name if m else '') for o in srcs for m in o.data.materials})
    IDC = {}
    for i, mn in enumerate(mats):
        h = (i * 0.61803398875) % 1.0; v = 0.95 if i % 2 == 0 else 0.65; s = 0.85 if i % 3 else 0.55
        IDC[mn] = colorsys.hsv_to_rgb(h, s, v) + (1.0,)
    sc = D.scenes.new('_' + S); mat = D.materials.new(S); out = []
    for o in srcs:
        src = o.data; names = [m.name if m else '' for m in src.materials]
        if src.uv_layers.get('UV_TEX') is None: raise RuntimeError('no UV_TEX on ' + o.name)
        Mw = o.matrix_world.copy(); Mn = Mw.to_3x3().inverted().transposed()
        src.calc_loop_triangles(); uvs = src.uv_layers['UV_TEX'].data; cn = src.corner_normals
        tm = D.meshes.new('%s_%s' % (PFX[S], o.name))
        flip = Mw.to_3x3().determinant() < 0
        order = (lambda seq: tuple(seq)[::-1]) if flip else (lambda seq: tuple(seq))
        tm.from_pydata([Mw @ v.co for v in src.vertices], [], [order(t.vertices) for t in src.loop_triangles]); tm.update()
        tu = tm.uv_layers.new(name='UV_TEX'); tc = tm.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER')
        for ti, t in enumerate(src.loop_triangles):
            tp = tm.polygons[ti]; c = IDC[names[src.polygons[t.polygon_index].material_index] if names else '']
            for j, li in enumerate(order(t.loops)):
                tu.data[tp.loop_start + j].uv = uvs[li].uv; tc.data[tp.loop_start + j].color = c
            tp.use_smooth = True
        tm.normals_split_custom_set([tuple((Mn @ cn[li].vector).normalized()) for t in src.loop_triangles for li in order(t.loops)])
        tm.materials.append(mat)
        ob = D.objects.new(tm.name, tm); sc.collection.objects.link(ob)
        out.append({'obj': ob.name, 'src': o.name, 'tris': len(tm.polygons), 'mirrored': bool(flip)})
    f = os.path.join(OUTD, S + '.fbx')
    with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
        bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                                 use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
    json.dump({'file': f, 'size': os.path.getsize(f), 'parts': out, 'tris': sum(p['tris'] for p in out),
               'id_colours': {k: [round(c, 3) for c in v[:3]] for k, v in IDC.items()}}, open(os.path.join(OUTD, S + '_fbx.json'), 'w'), indent=1)
    print('WTN_FBX_DONE', f, len(out))

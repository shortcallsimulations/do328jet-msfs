# Painter mesh for texture set 'FUSELAGE' (8K, UV layout r5 'UV_TEX'; background on the main file after the UV apply, nothing saved):
# the 57 FUSELAGE-set objects at their frame-0 world positions (transform baked into the vertices; DOOR_MainRails_L is scaled to 0 at
# frame 0 and is left out - its UVs are parked in the corner), ALL faces (side template + in-place + other parts + hidden 1/8), one
# material 'FUSELAGE' (= one Painter texture set), face-corner colour 'ID' from the original materials (fixed palette, json legend),
# triangulated as the sim export (loop triangles) with the model's corner normals as custom normals (as the AVX / STBY / DU meshes).
#   usage: blender -b <main.blend> --python _fus_painter_fbx.py -- <out_dir>
import bpy, os, sys, json, colorsys
from mathutils import Matrix
D = bpy.data
OUTD = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUTD, exist_ok=True)
SET = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
SKIP = {'DOOR_MainRails_L'}
bpy.context.scene.frame_set(0)
srcs = [D.objects[n] for n in SET if n not in SKIP and D.objects.get(n) is not None and D.objects[n].type == 'MESH']
mats = sorted({(m.name if m else '') for o in srcs for m in o.data.materials})
# fixed, well-separated ID colours (golden-ratio hues, 2 value levels)
IDC = {}
for i, mn in enumerate(mats):
    h = (i * 0.61803398875) % 1.0; v = 0.95 if i % 2 == 0 else 0.65; s = 0.85 if i % 3 else 0.55
    IDC[mn] = colorsys.hsv_to_rgb(h, s, v) + (1.0,)
sc = D.scenes.new('_FUS_PAINTER'); mat = D.materials.new('FUSELAGE'); out = []
for o in srcs:
    src = o.data; names = [m.name if m else '' for m in src.materials]
    if src.uv_layers.get('UV_TEX') is None: raise RuntimeError('no UV_TEX on ' + o.name)
    Mw = o.matrix_world.copy(); Mn = Mw.to_3x3().inverted().transposed()
    src.calc_loop_triangles(); uvs = src.uv_layers['UV_TEX'].data; cn = src.corner_normals
    tm = D.meshes.new('FUS_' + o.name)
    flip = Mw.to_3x3().determinant() < 0                  # mirrored object: keep the triangles facing out after baking the transform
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
for x in D.objects: x.select_set(False)
f = os.path.join(OUTD, 'FUSELAGE.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
json.dump({'file': f, 'size': os.path.getsize(f), 'parts': out, 'tris': sum(p['tris'] for p in out), 'skipped': sorted(SKIP),
           'id_colours': {k: [round(c, 3) for c in v[:3]] for k, v in IDC.items()}}, open(os.path.join(OUTD, 'FUSELAGE_fbx.json'), 'w'), indent=1)
print('FUS_FBX_DONE', f, len(out))

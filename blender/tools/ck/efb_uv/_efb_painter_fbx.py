# Painter mesh for texture set 'EFB' (background, on the review copy review\efb_uv\DO328JET_review_efb_uv.blend after _efb_uv_build.py,
# nothing saved): the master parts with UV_TEX (EFB case, mount) - each in its own local frame (object scale applied), 0.5 m apart
# along X (no overlap for baking), ONLY the textured faces (screen, glass, logo faces removed), one material 'EFB' (= one Painter texture set), face-corner colour 'ID' from the original materials,
# triangulated as the sim export (loop triangles) with the model's corner normals as custom normals (as tools/ck/avx_uv/_avx_painter_fbx.py).
import bpy, os, json, bmesh
from mathutils import Matrix, Vector
D = bpy.data
OUTD = r"C:\dev\do328jet\blender\tex\efb"; os.makedirs(OUTD, exist_ok=True)
TEX = {'M_EFB_Case', 'M_EFB_CaseDark', 'M_EFB_Plate', 'M_EFB_Mount', 'M_EFB_Cup', 'M_EFB_Ball', 'M_EFB_Metal'}
IDC = {'M_EFB_Case': (0.20, 0.45, 0.90, 1), 'M_EFB_CaseDark': (0.05, 0.05, 0.05, 1), 'M_EFB_Plate': (0.95, 0.85, 0.20, 1), 'M_EFB_Mount': (0.85, 0.20, 0.75, 1),
       'M_EFB_Cup': (0.15, 0.85, 0.30, 1), 'M_EFB_Ball': (0.10, 0.65, 0.75, 1), 'M_EFB_Metal': (0.90, 0.55, 0.15, 1)}
masters = sorted({o['tex_master'] for o in D.objects if o.type == 'MESH' and o.get('tex_set') == 'EFB'})
sc = D.scenes.new('_EFB_PAINTER'); mat = D.materials.new('EFB'); out = []
for k, n in enumerate(masters):
    src = D.objects[n]; me = src.data.copy(); me.name = 'EFB_' + n.replace('CKPT_', '')
    for l in [l for l in me.uv_layers if l.name != 'UV_TEX']: me.uv_layers.remove(l)
    names = [m.name if m else '' for m in me.materials]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] not in TEX], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    S = src.matrix_world.to_scale(); bmesh.ops.scale(bm, vec=S, verts=bm.verts)
    bm.to_mesh(me); bm.free(); me.update()
    col = me.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        c = IDC.get(names[p.material_index], (0.5, 0.5, 0.5, 1))
        for li in p.loop_indices: col.data[li].color = c
    me.calc_loop_triangles(); uvs = me.uv_layers['UV_TEX'].data; idc = me.color_attributes['ID'].data
    tm = D.meshes.new(me.name + '_tri'); tm.from_pydata([v.co.copy() for v in me.vertices], [], [tuple(t.vertices) for t in me.loop_triangles]); tm.update()
    tu = tm.uv_layers.new(name='UV_TEX'); tc = tm.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER')
    for ti, t in enumerate(me.loop_triangles):
        tp = tm.polygons[ti]
        for j, li in enumerate(t.loops):
            tu.data[tp.loop_start + j].uv = uvs[li].uv; tc.data[tp.loop_start + j].color = idc[li].color
        tp.use_smooth = True
    cn = me.corner_normals
    tm.normals_split_custom_set([tuple(cn[li].vector) for t in me.loop_triangles for li in t.loops])
    tm.materials.append(mat); D.meshes.remove(me); me = tm; me.name = me.name.replace('_tri', '')
    o = D.objects.new(me.name, me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(Vector((0.5 * k, 0, 0)))
    out.append({'obj': o.name, 'src': n, 'tris': len(me.polygons), 'scale': [round(x, 5) for x in S]})
for o in D.objects: o.select_set(False)
f = os.path.join(OUTD, 'EFB_units.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
json.dump({'file': f, 'parts': out, 'size': os.path.getsize(f)}, open(os.path.join(OUTD, 'EFB_units_fbx.json'), 'w'), indent=1)
print('EFB_FBX_DONE', f, len(out))

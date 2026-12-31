# Painter mesh for texture set 'AVX' (background, main file after the UV apply, nothing saved): the 22 master parts with UV_TEX (GP-300 body,
# button, knobs, push caps, pitch wheel; LC-60 body + 3 buttons; CD-850 body, 4 buttons, 2 knobs) - each in its own local frame, 0.5 m
# apart along X (no overlap for baking), ONLY the textured faces (legends / lit parts / glass / LCD / display window removed), one material
# 'AVX' (= one Painter texture set), face-corner colour 'ID' from the original materials, triangulated as the sim export (loop triangles)
# with the model's corner normals as custom normals (same as tools/ck/du_uv/_du_painter_fbx.py).
import bpy, os, json, bmesh
from mathutils import Matrix, Vector
D = bpy.data
OUTD = r"C:\dev\do328jet\blender\tex\avx"; os.makedirs(OUTD, exist_ok=True)
TEX = {'M_FGP_Body', 'M_FGP_Bezel', 'M_OH_Back', 'M_FGP_Btn', 'M_OH_Knob', 'M_OH_KnobLine', 'M_FGP_Arrow',
       'M_LC60_Body', 'M_LC60_Face', 'M_LC60_Btn', 'M_CDH_Body', 'M_CDH_Frame', 'M_CDH_Btn'}
IDC = {'M_FGP_Body': (0.20, 0.45, 0.90, 1), 'M_FGP_Bezel': (0.05, 0.05, 0.05, 1), 'M_OH_Back': (0.50, 0.50, 0.50, 1), 'M_FGP_Btn': (0.95, 0.85, 0.20, 1),
       'M_OH_Knob': (0.85, 0.20, 0.75, 1), 'M_OH_KnobLine': (0.95, 0.95, 0.95, 1), 'M_FGP_Arrow': (0.90, 0.55, 0.15, 1),
       'M_LC60_Body': (0.15, 0.85, 0.30, 1), 'M_LC60_Face': (0.10, 0.65, 0.75, 1), 'M_LC60_Btn': (0.95, 0.85, 0.20, 1),
       'M_CDH_Body': (0.75, 0.30, 0.20, 1), 'M_CDH_Frame': (0.05, 0.05, 0.05, 1), 'M_CDH_Btn': (0.95, 0.85, 0.20, 1)}
masters = sorted({o['tex_master'] for o in D.objects if o.type == 'MESH' and o.get('tex_set') == 'AVX'})
sc = D.scenes.new('_AVX_PAINTER'); mat = D.materials.new('AVX'); out = []
for k, n in enumerate(masters):
    src = D.objects[n]; me = src.data.copy(); me.name = 'AVX_' + n.replace('CKPT_', '').replace('GS_', '')
    for l in [l for l in me.uv_layers if l.name != 'UV_TEX']: me.uv_layers.remove(l)
    names = [m.name if m else '' for m in me.materials]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if names[f.material_index] not in TEX], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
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
    out.append({'obj': o.name, 'src': n, 'tris': len(me.polygons)})
for o in D.objects: o.select_set(False)
f = os.path.join(OUTD, 'AVX_panel_units.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
json.dump({'file': f, 'parts': out, 'size': os.path.getsize(f)}, open(os.path.join(OUTD, 'AVX_panel_units_fbx.json'), 'w'), indent=1)
print('AVX_FBX_DONE', f, len(out))

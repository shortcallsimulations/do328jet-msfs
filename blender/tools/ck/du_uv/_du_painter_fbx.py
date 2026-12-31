# Painter mesh for texture set 'DU' (background, main file, nothing saved): the 5 unique parts with UV_TEX - MFD_L bezel, the PRE-CLIP
# PFD bezel (Model\DO328JET_Exterior_pre_cr.blend - the shared PFD layout; PFD_L's clipped corner would otherwise bake onto PFD_R's
# visible inboard corner), '<' key, key, knob - each copy in its own local frame, 0.3 m apart along X (no overlap for baking), one
# material 'DU' (= one Painter texture set) and a face-corner colour attribute 'ID' from the original materials (Painter ID map);
# triangulated as the sim export (loop triangles) so the tangent space matches.
import bpy, os, json
from mathutils import Matrix, Vector
D = bpy.data
OUTD = r"C:\dev\do328jet\blender\tex\du"; os.makedirs(OUTD, exist_ok=True)
PARTS = ['CKPT_DU_MFD_L_Bezel', 'CKPT_DU_PFD_L_Bezel', 'CKPT_DU_MFD_L_Bezel_KEY0', 'CKPT_DU_MFD_L_Bezel_KEY1', 'CKPT_DU_MFD_L_Bezel_KNOB']
with D.libraries.load(r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend", link=False) as (s, d):
    d.meshes = [D.objects['CKPT_DU_PFD_L_Bezel'].data.name]
pristine = d.meshes[0]
IDC = {'M_DU_Face': (0.20, 0.45, 0.90, 1), 'M_DU_Mask': (0.05, 0.05, 0.05, 1), 'M_DU_Strip': (0.90, 0.55, 0.15, 1), 'M_DU_Cell': (0.15, 0.85, 0.30, 1),
       'M_DU_Logo': (0.95, 0.95, 0.95, 1), 'M_GP_Screw': (0.85, 0.20, 0.75, 1), 'M_DU_Key': (0.95, 0.85, 0.20, 1)}
sc = D.scenes.new('_DU_PAINTER'); mat = D.materials.new('DU')
out = []
for k, n in enumerate(PARTS):
    src = D.objects[n]
    me = (pristine if n == 'CKPT_DU_PFD_L_Bezel' else src.data).copy(); me.name = 'DU_' + n.replace('CKPT_DU_', '')
    if 'UV_TEX' not in me.uv_layers:   # pristine mesh: take the UVs of the current PFD_L (same topology)
        lay = me.uv_layers.new(name='UV_TEX'); s2 = src.data.uv_layers['UV_TEX'].data
        for i in range(len(me.loops)): lay.data[i].uv = s2[i].uv
    for l in [l for l in me.uv_layers if l.name != 'UV_TEX']: me.uv_layers.remove(l)
    names = [m.name if m else '' for m in me.materials]
    col = me.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        c = IDC.get(names[p.material_index], (0.5, 0.5, 0.5, 1))
        for li in p.loop_indices: col.data[li].color = c
    me.materials.clear(); me.materials.append(mat)
    # triangulated exactly as the sim export (Blender loop triangles), so Painter's tangent space = the glTF's
    me.calc_loop_triangles(); uvs = me.uv_layers['UV_TEX'].data; idc = me.color_attributes['ID'].data
    tm = D.meshes.new(me.name + '_tri'); tm.from_pydata([v.co.copy() for v in me.vertices], [], [tuple(t.vertices) for t in me.loop_triangles]); tm.update()
    tu = tm.uv_layers.new(name='UV_TEX'); tc = tm.color_attributes.new('ID', 'BYTE_COLOR', 'CORNER')
    for ti, t in enumerate(me.loop_triangles):
        tp = tm.polygons[ti]
        for j, li in enumerate(t.loops):
            tu.data[tp.loop_start + j].uv = uvs[li].uv; tc.data[tp.loop_start + j].color = idc[li].color
        tp.use_smooth = True
    # keep the shading of the model (hard edges): per-corner normals of the original as custom normals on the triangles
    cn = me.corner_normals
    tm.normals_split_custom_set([tuple(cn[li].vector) for t in me.loop_triangles for li in t.loops])
    tm.materials.append(mat); D.meshes.remove(me); me = tm; me.name = me.name.replace('_tri', '')
    o = D.objects.new(me.name, me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(Vector((0.3 * k, 0, 0)))
    out.append({'obj': o.name, 'src': 'pre_cr pristine' if n == 'CKPT_DU_PFD_L_Bezel' else n, 'faces': len(me.polygons)})
bpy.context.window.scene = sc if bpy.context.window else None
for o in D.objects: o.select_set(False)
for o in sc.objects: o.select_set(True)
f = os.path.join(OUTD, 'DU_bezels.fbx')
with bpy.context.temp_override(scene=sc, view_layer=sc.view_layers[0]):
    bpy.ops.export_scene.fbx(filepath=f, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
                             use_tspace=True, colors_type='LINEAR', bake_anim=False, path_mode='STRIP')
json.dump({'file': f, 'parts': out, 'size': os.path.getsize(f)}, open(os.path.join(OUTD, 'DU_bezels_fbx.json'), 'w'), indent=1)
print('DU_FBX_DONE', f)

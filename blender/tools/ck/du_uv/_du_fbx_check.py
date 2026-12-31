import bpy, json
bpy.ops.import_scene.fbx(filepath=r"C:\dev\do328jet\blender\tex\du\DU_bezels.fbx")
R = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data; dims = [round(x * 1000, 1) for x in o.dimensions]
    uv = me.uv_layers.get('UV_TEX'); u = [l.uv for l in uv.data] if uv else []
    R.append({'obj': o.name, 'tris': len(me.polygons), 'dims_mm': dims, 'uv': [l.name for l in me.uv_layers], 'colors': [c.name for c in me.color_attributes],
              'custom_normals': me.has_custom_normals, 'uv_range': [round(min(x[0] for x in u), 3), round(max(x[0] for x in u), 3), round(min(x[1] for x in u), 3), round(max(x[1] for x in u), 3)] if u else None,
              'mats': [m.name for m in me.materials if m]})
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\du_uv\_du_fbx_check.json", 'w'), indent=1)
print('FBXCHECK_DONE')

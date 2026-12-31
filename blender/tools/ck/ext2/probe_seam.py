import bpy, bmesh, json, sys
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
bpy.context.scene.frame_set(0)
R = {}
for n in ('DOOR_HydA_L',):
    o = bpy.data.objects[n]; me = o.data
    R[n] = {'has_custom_normals': me.has_custom_normals, 'sharp_attr': 'sharp_edge' in me.attributes, 'sharp_face_attr': 'sharp_face' in me.attributes,
            'attrs': [a.name for a in me.attributes], 'uv_layers': [l.name for l in me.uv_layers]}
    bm = bmesh.new(); bm.from_mesh(me)
    sh = sum(1 for e in bm.edges if not e.smooth); R[n]['sharp_edges'] = sh
    R[n]['flat_faces'] = sum(1 for f in bm.faces if not f.smooth)
    bm.free()
json.dump(R, open(REP, 'w'), indent=1)

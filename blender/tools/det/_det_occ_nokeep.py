# DETAILS occluder FBX without the set's own clear-lens faces (2026-11-13).  _set_painter_fbx.py writes 'OCC_<obj>_keep' = the set
# objects' tex_keep faces; for DETAILS those are all clear / coloured lenses and landing-light covers, which must not shade the lamps,
# reflectors and wells behind them in the occluder AO pass.  Everything else is copied unchanged.
#   blender -b --factory-startup --python _det_occ_nokeep.py -- <in_occ.fbx> <out_occ.fbx> <fbx.json>
import bpy, sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, FJ = a[0], a[1], a[2]
J = json.load(open(FJ)); SETO = {p['src'] for p in J['parts']}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=IN)
drop = [o.name for o in bpy.data.objects if o.name.startswith('OCC_') and o.name.endswith('_keep') and o.name[4:-5] in SETO]
for n in drop: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
keep_n = len([o for o in bpy.data.objects if o.type == 'MESH'])
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=False, object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', bake_anim=False, path_mode='STRIP')
R = {'in': IN, 'out': OUT, 'dropped': drop, 'meshes': keep_n, 'size': os.path.getsize(OUT)}
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('NOKEEP_DONE', R)

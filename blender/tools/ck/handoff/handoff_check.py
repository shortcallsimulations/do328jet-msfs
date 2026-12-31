import bpy, json, sys, os
OUT = sys.argv[sys.argv.index('--') + 1:][0]
D = bpy.data
R = {'file': D.filepath, 'libs': [(l.name, l.filepath, os.path.exists(bpy.path.abspath(l.filepath))) for l in D.libraries],
     'linked_objs': sum(1 for o in D.objects if o.library), 'local_objs': sum(1 for o in D.objects if not o.library),
     'keep': sum(1 for o in D.objects if not o.library and o.get('handoff') == 'KEEP'), 'free': sum(1 for o in D.objects if not o.library and o.get('handoff') == 'FREE'),
     'imgs_unpacked': [i.name for i in D.images if i.source == 'FILE' and not i.packed_file and not i.library],
     'instance': [(o.name, o.instance_collection.name if o.instance_collection else None) for o in D.objects if o.instance_type == 'COLLECTION'],
     'texts': [t.name for t in D.texts], 'actions': len(D.actions), 'collections_top': [c.name for c in bpy.context.scene.collection.children]}
json.dump(R, open(OUT, 'w'), indent=1); print('HCHK', R)

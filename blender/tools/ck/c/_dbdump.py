
import bpy, json, sys
out = sys.argv[sys.argv.index('--')+1]
d = {}
for attr in ('objects','meshes','materials','images','node_groups','actions','collections','cameras','lights','curves','textures','worlds','scenes'):
    coll = getattr(bpy.data, attr); d[attr] = sorted(x.name for x in coll)
d['users0'] = sorted('%s:%s' % (attr, x.name) for attr in ('meshes','materials','images','node_groups','actions','textures') for x in getattr(bpy.data, attr) if x.users == 0)
d['packed'] = sorted(i.name for i in bpy.data.images if i.packed_file)
json.dump(d, open(out, 'w'))

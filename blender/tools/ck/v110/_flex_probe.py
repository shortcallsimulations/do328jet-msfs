# v1.10 wing flex: probe how Blender's glTF importer brings in the skinned test export (armature, bones, actions, NLA, vertex groups)
#   blender -b --factory-startup --python _flex_probe.py -- <gltf> <out.json>
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; GL, OUT = a[0], a[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
R = {}
try:
    bpy.ops.import_scene.gltf(filepath=GL)
    R['arm'] = [(o.name, [b.name for b in o.data.bones][:40], o.parent.name if o.parent else '') for o in bpy.data.objects if o.type == 'ARMATURE']
    R['skinned'] = [(o.name, len(o.vertex_groups), [m.type + ':' + (m.object.name if getattr(m, 'object', None) else '') for m in o.modifiers], o.parent.name if o.parent else '', o.parent_type)
                    for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups]
    R['wfx_objs'] = [(o.name, o.type, o.parent.name if o.parent else '', o.parent_type, o.parent_bone) for o in bpy.data.objects if 'WFX' in o.name or (o.parent and 'WFX' in o.parent.name)][:80]
    R['actions'] = sorted(ac.name for ac in bpy.data.actions if 'flex' in ac.name.lower())[:60]
    R['n_actions'] = len(bpy.data.actions)
    def ad(o):
        d = o.animation_data
        if not d: return None
        return {'act': d.action.name if d.action else None, 'nla': [t.name for t in d.nla_tracks][:20],
                'slot': getattr(getattr(d, 'action_slot', None), 'name_display', None)}
    R['anim'] = {o.name: ad(o) for o in bpy.data.objects if o.type == 'ARMATURE' or o.name.startswith(('WFX', 'WING_Flap_L', 'NAC_CowlDoorL_L'))}
except Exception as ex:
    import traceback; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT, 'w'), indent=1, default=str)

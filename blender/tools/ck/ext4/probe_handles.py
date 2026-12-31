# ext4 probe: door handle objects (frame 0) - transforms, bbox in the door's frame, animation, materials, door skin around them
import bpy, sys, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
R = {}
names = [o.name for o in bpy.data.objects if 'Handle' in o.name and o.type == 'MESH']
for n in sorted(names):
    o = bpy.data.objects[n]; me = o.data
    W = [o.matrix_world @ v.co for v in me.vertices]
    lo = [min(p[i] for p in W) for i in range(3)] if W else None; hi = [max(p[i] for p in W) for i in range(3)] if W else None
    an = {}
    if o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        try:
            fcs = list(act.fcurves)
        except Exception:
            fcs = []
            try:
                for l in act.layers:
                    for s in l.strips:
                        for cb in s.channelbags: fcs += list(cb.fcurves)
            except Exception: pass
        for fc in fcs:
            an['%s[%d]' % (fc.data_path, fc.array_index)] = [(round(k.co[0], 1), round(k.co[1], 4)) for k in fc.keyframe_points][:8]
        an['_action'] = act.name
    R[n] = {'parent': o.parent.name if o.parent else '', 'loc_world': [round(x, 4) for x in o.matrix_world.translation], 'rot_euler': [round(x, 4) for x in o.rotation_euler],
            'rot_mode': o.rotation_mode, 'scale': [round(x, 4) for x in o.scale], 'nv': len(me.vertices), 'nf': len(me.polygons),
            'lo': [round(x, 4) for x in lo] if lo else None, 'hi': [round(x, 4) for x in hi] if hi else None,
            'mats': [s.material.name if s.material else None for s in o.material_slots], 'anim': an, 'mods': [m.type for m in o.modifiers],
            'data_users': me.users, 'coll': [c.name for c in o.users_collection], 'props': {k: str(o[k])[:60] for k in o.keys()}}
# materials
for m in ('M_Recess', 'M_HandleLens', 'M_Alu', 'M_Chrome', 'M_Dark', 'M_Door', 'M_HandleScrew', 'M_HandleRed', 'M_HatchHub'):
    mm = bpy.data.materials.get(m)
    if mm: R['MAT_' + m] = {'c': [round(x, 3) for x in mm.diffuse_color], 'r': round(mm.roughness, 3), 'm': round(mm.metallic, 3), 'keep': 'tex_keep' in mm.keys()}
json.dump(R, open(OUT, 'w'), indent=1)

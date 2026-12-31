# DO328JET v0.63 - entrance step: the step box in front of the entrance riser is removed (the author's cabin-door photo: one ~0.2 m step from
# the passage up to the cockpit's aft floor level; he OK'd 'the step box is gone').  Deletes CKPT_StepStowage* (box, carpeted top, door
# with its 'door_step_stowage' action, contents: TMJ Fig. 2 emergency equipment - axe, extinguisher, PBE).  Idempotent.
import bpy
STEP63 = {'deleted': []}
for o in [o for o in bpy.data.objects if o.name.startswith('CKPT_StepStowage')]:
    ad = o.animation_data; acts = [ad.action] if ad and ad.action else []
    me = o.data if o.type == 'MESH' else None; STEP63['deleted'].append(o.name)
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
    for a in acts:
        if a and a.users == 0: bpy.data.actions.remove(a)
a = bpy.data.actions.get('door_step_stowage_CKPT_StepStowageDoor')
if a and a.users == 0: bpy.data.actions.remove(a); STEP63['deleted'].append(a.name)

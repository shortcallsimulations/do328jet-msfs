# read-only: full custom properties of the door-area objects
import bpy, sys, json
OUT = sys.argv[sys.argv.index('--') + 1:][0]
R = {}
for n in ('FUS_DoorFrameMain_L', 'FUS_DoorSillMain_L', 'CAB_Liner', 'DOOR_Main_L', 'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainStructure_L', 'FUS_DoorSeals'):
    o = bpy.data.objects.get(n)
    if o: R[n] = {k: str(o[k]) for k in o.keys() if not k.startswith('_')}
    if o and o.type == 'MESH':
        R[n]['_mods'] = [(m.type, m.name, getattr(m, 'object', None) and m.object.name, getattr(m, 'collection', None) and m.collection.name) for m in o.modifiers]
json.dump(R, open(OUT, 'w'), indent=1)

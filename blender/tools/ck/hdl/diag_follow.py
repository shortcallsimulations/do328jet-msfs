import bpy, sys, json
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene; vl = bpy.context.view_layer; R = {}
for door, lev in (('DOOR_Main_L', 'DOOR_MainHandleLever_L'), ('DOOR_Service_R', 'DOOR_ServiceHandleLever_R'), ('DOOR_Baggage_L', 'DOOR_BaggageHandleLever_L')):
    d = bpy.data.objects[door]; l = bpy.data.objects[lev]; rows = {}
    for F in (0, 22, 30, 50, 75, 100):
        sc.frame_set(F); vl.update()
        rel = d.matrix_world.inverted() @ l.matrix_world
        rows[F] = {'lever_world': [round(x, 3) for x in l.matrix_world.translation], 'door_world': [round(x, 3) for x in d.matrix_world.translation], 'rel': [round(x, 4) for x in rel.translation]}
    R[lev] = {'parent': l.parent.name if l.parent else None, 'parent_type': l.parent_type, 'rows': rows}
json.dump(R, open(REP, 'w'), indent=1)

import bpy, json, sys, numpy as np, bmesh
OUT = sys.argv[sys.argv.index('--') + 1]
def closed_outward(me):
    ne = len(me.edges); nl = len(me.loops)
    if ne == 0 or nl == 0: return ('empty',)
    le = np.zeros(nl, dtype=np.int64); me.loops.foreach_get('edge_index', le)
    bc = np.bincount(le, minlength=ne)
    co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tv = np.zeros(nt*3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
    vol = np.einsum('ij,ij->i', co[tv[:, 0]], np.cross(co[tv[:, 1]], co[tv[:, 2]])).sum()/6.0
    bad = np.nonzero(bc != 2)[0]
    info = {'edges': ne, 'bad_edges': int(len(bad)), 'counts': {int(k): int(v) for k, v in zip(*np.unique(bc[bad], return_counts=True))}, 'vol': float(vol)}
    if len(bad):
        ev = np.zeros(ne*2, dtype=np.int64); me.edges.foreach_get('vertices', ev); ev = ev.reshape(-1, 2)
        info['bad_at'] = [co[ev[b]].mean(0).round(4).tolist() for b in bad[:12]]
    return info
dg = bpy.context.evaluated_depsgraph_get(); R = {}
for n in ['HATCH_TypeIII_L', 'HATCH_TypeIII_R', 'HATCH_TypeIII_L_ExtHandle', 'DOOR_Main_L', 'DOOR_Service_R', 'DOOR_Baggage_L', 'DOOR_MainHandleLever_L', 'DOOR_ServiceHandleLever_R', 'DOOR_MainHandle_L', 'DOOR_ServiceHandle_R']:
    o = bpy.data.objects.get(n)
    if not o: continue
    oe = o.evaluated_get(dg); me = oe.to_mesh(); R[n] = closed_outward(me); oe.to_mesh_clear()
json.dump(R, open(OUT, 'w'), indent=1)

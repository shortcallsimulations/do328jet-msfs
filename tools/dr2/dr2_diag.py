# dr2 r1 diagnostic: where do DOOR_MainRails_L vertices cross the forward jamb plane (STA 5.0935) inside the lining's WL / BL band?
import bpy, sys, json, numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]
sc = bpy.context.scene; R = {}
jl = bpy.data.objects.get('FUS_DoorJambMain_L')
co = np.array([v.co[:] for v in jl.data.vertices]) if jl else None
R['lining_fwd_bl'] = [float(co[co[:, 1] < 5.4][:, 0].min()), float(co[co[:, 1] < 5.4][:, 0].max())] if jl else None
o = bpy.data.objects['DOOR_MainRails_L']
for fr in list(range(70, 101, 2)):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); m = ev.to_mesh()
    c = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c); c = c.reshape(-1, 3).astype(np.float64)
    M = np.array(ev.matrix_world); W = c @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear()
    ins = (W[:, 2] > 1.785) & (W[:, 2] < 3.415) & (W[:, 0] > 0.64) & (W[:, 0] < 1.18) & (W[:, 1] < 5.0935)
    R[fr] = {'scale': [round(x, 3) for x in ev.matrix_world.to_scale()], 'n_cross': int(ins.sum()), 'bbox_all': [W.min(0).round(3).tolist(), W.max(0).round(3).tolist()],
             'cross_bbox': [W[ins].min(0).round(3).tolist(), W[ins].max(0).round(3).tolist()] if ins.any() else None}
sc.frame_set(0)
json.dump(R, open(OUT, 'w'), indent=1)

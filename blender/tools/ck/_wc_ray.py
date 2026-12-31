# DO328JET window-corner check: per-pixel first-hit labels from solved photo cameras (timer job, read-only).
# exec() with CAMS = [{'name','R','C','f','cx','cy','W','H', 'rois': [[u0,v0,u1,v1], ...], 'step': 1}], BOX (world AABB of geometry to use),
# HIDE (name prefixes skipped).  Writes OUT/<cam>_<k>_lab.npy (uint16, rows v, cols u), _t.npy (float32 distance), _names.json
# and C:\dev\do328jet\blender\tools\ck\_wc_ray_result.json.  Nothing in the model is changed.
import bpy, json, time, os, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
RP = r"C:\dev\do328jet\blender\tools\ck\_wc_ray_result.json"
CAMS = globals().get('CAMS', []); OUT = globals().get('OUT', r"C:\dev\do328jet\blender\review\wc")
BOX = globals().get('BOX', [[-1.4, 2.6, 2.2], [1.4, 5.2, 3.8]])
HIDE = tuple(globals().get('HIDE', ['CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'CKPT_SeatFleece',
              'CKPT_HandMic', 'CKPT_MicHolder', 'CKPT_MicCord', 'FUS_Wiper', 'CKPT_Observer']))
SKIP = ('CUT', 'REF_', 'BAKE_', 'BP_', 'LIVE_', 'INT_EnvOccluder', 'PrevCam', 'CmpCam', 'WF1_')
def _run():
    R = {'ok': False}; t0 = time.time()
    try:
        os.makedirs(OUT, exist_ok=True)
        dg = bpy.context.evaluated_depsgraph_get()
        lo = Vector(BOX[0]); hi = Vector(BOX[1])
        V = []; F = []; owner = []; names = []
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.hide_render or o.hide_viewport: continue
            if o.name.startswith(SKIP) or o.name.startswith(HIDE): continue
            if o.get('msfs_env_occluder'): continue
            if o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials): continue
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if any(max(b[i] for b in bb) < lo[i] or min(b[i] for b in bb) > hi[i] for i in range(3)): continue
            oe = o.evaluated_get(dg); me = oe.to_mesh()
            M = oe.matrix_world; me.calc_loop_triangles()
            n0 = len(V); nv = len(me.vertices)
            co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            Mn = np.array(M); co = co @ Mn[:3, :3].T + Mn[:3, 3]
            nt = len(me.loop_triangles); tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
            oe.to_mesh_clear()
            if nt == 0: continue
            V.extend(co.tolist()); F.extend((tri + n0).tolist()); names.append(o.name); owner.append(len(F))
        R['nobj'] = len(names); R['ntri'] = len(F); R['t_build0'] = round(time.time() - t0, 1)
        bvh = BVHTree.FromPolygons(V, F, all_triangles=True, epsilon=0.0)
        owner = np.array(owner); R['t_build'] = round(time.time() - t0, 1)
        json.dump(names, open(os.path.join(OUT, '_names.json'), 'w'))
        R['done'] = []
        for c in CAMS:
            Rm = Matrix(c['R']); RT = Rm.transposed(); C = Vector(c['C']); f = c['f']
            ppx = c['W'] / 2 + c.get('cx', 0.0); ppy = c['H'] / 2 + c.get('cy', 0.0); st = c.get('step', 1)
            for k, (u0, v0, u1, v1) in enumerate(c['rois']):
                us = np.arange(u0, u1, st); vs = np.arange(v0, v1, st)
                lab = np.zeros((len(vs), len(us)), np.uint16); tt = np.full((len(vs), len(us)), np.nan, np.float32)
                for j, v in enumerate(vs):
                    for i, u in enumerate(us):
                        d = (RT @ Vector(((u + 0.5 - ppx) / f, (v + 0.5 - ppy) / f, 1.0))).normalized()
                        loc, nrm, idx, dist = bvh.ray_cast(C, d, 30.0)
                        if loc is None: continue
                        lab[j, i] = int(np.searchsorted(owner, idx, side='right')) + 1; tt[j, i] = dist
                np.save(os.path.join(OUT, '%s_%d_lab.npy' % (c['name'], k)), lab); np.save(os.path.join(OUT, '%s_%d_t.npy' % (c['name'], k)), tt)
                R['done'].append('%s_%d' % (c['name'], k))
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': len(CAMS)}

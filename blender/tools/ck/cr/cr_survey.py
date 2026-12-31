# DO328JET cockpit rebuild - survey: world-space triangles of every mesh inside BOX (|BL| side by SIDE), for section plots (timer job).
# JOB = {'box': [[x0,y0,z0],[x1,y1,z1]], 'out': path, 'skip': prefixes}  -> {name: {'tris': [[[x,y,z]*3]...], 'coll': ..., 'mat': [...]}}
import bpy, json, time, traceback, numpy as np
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_survey_job.json"
JOB = globals().get('JOB', {})
def _run():
    R = {'ok': False}; t0 = time.time()
    try:
        lo = np.array(JOB['box'][0]); hi = np.array(JOB['box'][1]); skip = tuple(JOB.get('skip', ['REF_', 'BAKE_', 'BP_', 'LIVE_', 'CUT']))
        dg = bpy.context.evaluated_depsgraph_get(); S = {}
        for o in bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith(skip): continue
            bb = np.array([o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box])
            if (bb.max(0) < lo).any() or (bb.min(0) > hi).any(): continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
            n = len(me.vertices); nt = len(me.loop_triangles)
            if n == 0 or nt == 0: oe.to_mesh_clear(); continue
            co = np.empty(n*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            tv = np.empty(nt*3, int); me.loop_triangles.foreach_get('vertices', tv); tv = tv.reshape(-1, 3)
            tm = np.empty(nt, int); me.loop_triangles.foreach_get('material_index', tm)
            mats = [m.name if m else '' for m in me.materials]
            oe.to_mesh_clear()
            A = np.array(oe.matrix_world); W = co @ A[:3, :3].T + A[:3, 3]
            T = W[tv]; inside = ((T.max(1) >= lo) & (T.min(1) <= hi)).all(1)
            if not inside.any(): continue
            S[o.name] = {'tris': T[inside].round(5).tolist(), 'mi': tm[inside].tolist(), 'mats': mats,
                         'coll': [c.name for c in o.users_collection], 'hide_render': o.hide_render}
        json.dump(S, open(JOB['out'], 'w'), separators=(',', ':'))
        R.update(ok=True, n=len(S), tris=sum(len(v['tris']) for v in S.values()))
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    R['t'] = round(time.time()-t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': True}

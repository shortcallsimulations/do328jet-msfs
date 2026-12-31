# DO328JET cockpit rebuild step 3 - airframe lining cut under the lifted glareshield ends (timer job).  Faces of the candidate airframe meshes
# inside the junction boxes that some eye sees FIRST while lifted cockpit geometry (['cr_dz']) lies behind them within REACH are deleted
# (the generic lining / windshield-bottom reveal / seal that the lifted ear faces used to hide).  Old meshes kept as <mesh>_pre_cr (fake user).
import bpy, bmesh, json, time, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data
CAND = list(globals().get('CAND', ['CKPT_Liner', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R', 'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R']))
EYES = globals().get('EYES', [])
BOX = globals().get('BOX', [[0.50, 3.10, 2.76], [0.90, 3.66, 3.00]])     # |BL|, STA, WL
REACH = globals().get('REACH', 0.30); ITER = globals().get('ITER', 3)
RP = r"C:\dev\do328jet\blender\tools\ck\_cr_cut.json"
HIDE = ('CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB', 'CKPT_CrewSeat', 'CKPT_SeatFleece', 'CKPT_HandMic', 'CKPT_MicHolder',
        'CKPT_MicCord', 'FUS_Wiper', 'CKPT_Observer', 'CUT', 'REF_', 'BAKE_', 'BP_', 'LIVE_', 'INT_EnvOccluder', 'GLASS_', 'WF1_')
def inbox(P):
    return BOX[0][0] <= abs(P.x) <= BOX[1][0] and BOX[0][1] <= P.y <= BOX[1][1] and BOX[0][2] <= P.z <= BOX[1][2]
def _run():
    R = {'ok': False, 'iters': []}; t0 = time.time()
    try:
        dg = bpy.context.evaluated_depsgraph_get()
        for n in CAND:
            o = D.objects[n]
            if D.meshes.get(o.data.name + '_pre_cr') is None:
                b = o.data.copy(); b.name = o.data.name + '_pre_cr'; b.use_fake_user = True
        for it in range(ITER):
            V = []; F = []; own = []; names = []
            lo = Vector((-1.0, 2.9, 2.6)); hi = Vector((1.0, 4.4, 3.4))
            for o in D.objects:
                if o.type != 'MESH' or o.hide_render or o.name.startswith(HIDE): continue
                if o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials): continue
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                if any(max(b[i] for b in bb) < lo[i] or min(b[i] for b in bb) > hi[i] for i in range(3)): continue
                oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
                n0 = len(V); V += [M @ v.co for v in me.vertices]
                for p in me.polygons: F.append([n0 + i for i in p.vertices]); own.append((len(names), p.index))
                names.append(o.name); oe.to_mesh_clear()
            bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)
            lifted = {i for i, nm in enumerate(names) if D.objects[nm].get('cr_dz') is not None}
            cand_idx = {names.index(n): n for n in CAND if n in names}
            kill = {n: set() for n in CAND}; nray = 0
            for fi, (oi, pi) in enumerate(own):
                if oi not in cand_idx: continue
                pts = [V[k] for k in F[fi]]; c = sum(pts, Vector()) / len(pts)
                if not inbox(c): continue
                samples = [c] + [c + 0.7 * (p - c) for p in pts]
                for E in EYES:
                    E = Vector(E); hitk = False
                    for P in samples:
                        d = P - E; L = d.length; d.normalize(); nray += 1
                        loc, nrm, idx, dist = bvh.ray_cast(E, d, L + 0.01)
                        if idx != fi: continue
                        loc2, n2, idx2, d2 = bvh.ray_cast(loc + d * 0.0015, d, REACH)
                        if idx2 is not None and own[idx2][0] in lifted: hitk = True; break
                    if hitk: kill[cand_idx[oi]].add(pi); break
            done = {}
            for n, ks in kill.items():
                if not ks: continue
                o = D.objects[n]; me = o.data
                if me.users > 1: o.data = me = me.copy()
                bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(ks)], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
                done[n] = len(ks)
            R['iters'].append({'rays': nray, 'deleted': done})
            if not done: break
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': len(EYES)}

# DO328JET cockpit junction REVIEW (2026-10-18): remove airframe lining / seal / reveal faces that sit IN FRONT of the new closeout panels
# (an eye sees the face first and the closeout lies behind it within REACH).  Timer job; backups <mesh>_pre_jn (fake user).
import bpy, bmesh, json, time, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D = bpy.data
CAND = list(globals().get('CAND', ['CKPT_Liner', 'CKPT_Seal_Windshield_L', 'CKPT_Seal_Windshield_R', 'CKPT_Reveal_Windshield_L', 'CKPT_Reveal_Windshield_R',
                                   'CKPT_WFWindshieldSeal_L', 'CKPT_WFWindshieldSeal_R', 'CKPT_WFWindshield_L', 'CKPT_WFWindshield_R']))
TARGET = tuple(globals().get('TARGET', ('CKPT_GSCloseout_L', 'CKPT_GSCloseout_R')))
EYES = globals().get('EYES', []); REACH = globals().get('REACH', 0.12); ITER = globals().get('ITER', 2)
BOX = globals().get('BOX', [[0.50, 3.05, 2.60], [0.92, 3.60, 3.00]])
RP = globals().get("RP", r"C:\dev\do328jet\blender\tools\ck\_jn_cut.json")
def inbox(P): return BOX[0][0] <= abs(P.x) <= BOX[1][0] and BOX[0][1] <= P.y <= BOX[1][1] and BOX[0][2] <= P.z <= BOX[1][2]
def _run():
    R = {'ok': False, 'iters': []}; t0 = time.time()
    try:
        for n in CAND:
            o = D.objects.get(n)
            if o and D.meshes.get(o.data.name + '_pre_jn') is None:
                b = o.data.copy(); b.name = o.data.name + '_pre_jn'; b.use_fake_user = True
        for it in range(ITER):
            dg = bpy.context.evaluated_depsgraph_get()
            V = []; F = []; own = []; names = []
            lo = Vector((-1.0, 2.9, 2.5)); hi = Vector((1.0, 4.6, 3.4))
            for o in D.objects:
                if o.type != 'MESH' or o.hide_render or o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'LIVE_', 'GLASS_', 'INT_EnvOccluder', 'FUS_Wiper')): continue
                if o.data.materials and all(m is not None and m.name == 'M_OH_Click' for m in o.data.materials): continue
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                if any(max(b[i] for b in bb) < lo[i] or min(b[i] for b in bb) > hi[i] for i in range(3)): continue
                oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world
                n0 = len(V); V += [M @ v.co for v in me.vertices]
                for p in me.polygons: F.append([n0 + i for i in p.vertices]); own.append((len(names), p.index))
                names.append(o.name); oe.to_mesh_clear()
            bvh = BVHTree.FromPolygons(V, F, epsilon=0.0)
            tgt = {i for i, nm in enumerate(names) if nm in TARGET}
            cidx = {names.index(n): n for n in CAND if n in names}
            kill = {n: set() for n in CAND}
            for fi, (oi, pi) in enumerate(own):
                if oi not in cidx: continue
                pts = [V[k] for k in F[fi]]; c = sum(pts, Vector()) / len(pts)
                if not inbox(c): continue
                samples = [c] + [c + 0.6*(p - c) for p in pts]
                hit = False
                for E in EYES:
                    E = Vector(E)
                    if (E.x > 0) != (c.x > 0) and abs(E.x) > 0.1: continue
                    for P in samples:
                        d = P - E; L = d.length; d.normalize()
                        loc, nrm, idx, dist = bvh.ray_cast(E, d, L + 0.01)
                        if idx != fi: continue
                        loc2, n2, idx2, d2 = bvh.ray_cast(loc + d*0.0015, d, REACH)
                        if idx2 is not None and own[idx2][0] in tgt: hit = True; break
                    if hit: break
                if hit: kill[cidx[oi]].add(pi)
            done = {}
            for n, ks in kill.items():
                if not ks: continue
                o = D.objects[n]; me = o.data
                if me.users > 1: o.data = me = me.copy()
                bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(ks)], context='FACES'); bm.to_mesh(me); bm.free(); me.update()
                done[n] = len(ks)
            R['iters'].append(done)
            if not done: break
            bpy.context.view_layer.update()
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-2500:]
    R['t'] = round(time.time() - t0, 1); json.dump(R, open(RP, 'w')); return None
json.dump({'ok': None}, open(RP, 'w'))
bpy.app.timers.register(_run, first_interval=0.2)
result = {'started': len(EYES)}

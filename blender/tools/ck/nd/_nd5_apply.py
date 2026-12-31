# DO328JET NS5 nose fix - LIVE apply to the MAIN file (exec from the UI's Python; the work runs in a timer).  Only after the author's OK on
# review\nd5_r1 (sheet outputs/review/nd5_nose_fix_review.jpg).
# Guards: open file = main, not dirty, md5 BASE, field md5, no backup yet; backup do328jet_model\backups\DO328JET_Exterior_pre_nd5.blend.
# Same operations as _nd5_review.py: FUS_Fuselage / FUS_Body / FUS_Barrel moved by the NS5 radial field (outer + inner wall), skin-mounted
# exterior parts (contact < 10 mm, field > 0.3 mm) moved rigidly; the result (moved counts / extremes, rigid list) must equal the
# review report, else NOT saved (File > Revert).  Result -> tools\ck\nd\_nd5_apply_result.json
import bpy, bmesh, os, json, hashlib, shutil, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; BASE = '231f504ab44a6665ff3ccf3bc00bbbbe'
FJ = r"C:\dev\do328jet\blender\tools\ck\nd\_ns5_field.json"; FMD5 = '564f69cd3b2259df4a198c035b78c18b'
REV = r"C:\dev\do328jet\blender\review\nd5_r1\nd5_report.json"
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_nd5.blend"
OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_nd5_apply_result.json"
SKINS = ['FUS_Fuselage', 'FUS_Body', 'FUS_Barrel']
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def _run():
    R = {'t0': time.time()}
    try:
        D = bpy.data
        if os.path.normcase(D.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file')
        if D.is_dirty: raise RuntimeError('main file has unsaved changes')
        if _md5(MAIN) != BASE: raise RuntimeError('main file md5 drift')
        if _md5(FJ) != FMD5: raise RuntimeError('field md5 drift')
        if os.path.exists(BK): raise RuntimeError('backup exists: ' + BK)
        rev = json.load(open(REV))
        F = json.load(open(FJ)); FY = np.array(F['Y']); FTH = np.array(F['TH']); FZC = np.array(F['ZC']); FR0 = np.array(F['R0']); FR1 = np.array(F['R1'])
        def field(W):
            x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
            ok = (y > FY[0]) & (y < FY[-1])
            i = np.clip(np.searchsorted(FY, y)-1, 0, len(FY)-2); t = np.clip((y-FY[i])/(FY[i+1]-FY[i]), 0, 1)
            zc = FZC[i]*(1-t)+FZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
            j = np.clip(np.searchsorted(FTH, th)-1, 0, len(FTH)-2); u = np.clip((th-FTH[j])/(FTH[j+1]-FTH[j]), 0, 1)
            def bil(A): return (A[i, j]*(1-u)+A[i, j+1]*u)*(1-t)+(A[i+1, j]*(1-u)+A[i+1, j+1]*u)*t
            r0 = bil(FR0); dr = np.where(ok, bil(FR1)-r0, 0.0); depth = r-r0
            dr = np.where((depth > -0.13) & (depth < 0.10), dr, 0.0)
            e = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1)
            return dr[:, None]*e, dr, depth
        def world_co(o):
            me = o.data; co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            M = np.array(o.matrix_world); return co, M, co @ M[:3, :3].T + M[:3, 3]
        bpy.context.scene.frame_set(0)
        o = D.objects['FUS_Fuselage']; oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); t = BVHTree.FromBMesh(bm)
        rigid = {}
        for ob in D.objects:
            if ob.type != 'MESH' or ob.name in SKINS or ob.parent is not None: continue
            cols = [c.name for c in ob.users_collection]
            if not any(c.startswith('EXT_') for c in cols) or ob.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'GLASS_', 'FUS_Dorsal', 'FUS_Belly', 'FUS_Radome', 'FUS_Aft', 'QUAD')):
                continue
            bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
            if max(v.y for v in bb) < 2.1 or min(v.y for v in bb) > 3.75 or max(v.z for v in bb) < 2.2: continue
            co, M, W = world_co(ob)
            if len(W) == 0: continue
            Ws = W[::max(1, len(W)//3000)]; near = []
            for p in Ws:
                nn = t.find_nearest(Vector(p))
                if nn[0] is not None and nn[3] < 0.010: near.append(p)
            if not near: continue
            near = np.array(near); Dv, dr, _ = field(near)
            if np.abs(dr).max() > 0.0003: rigid[ob.name] = [Dv.mean(0).tolist(), round(float(np.abs(dr).max())*1000, 2), len(near)]
        bm.free()
        R['rigid'] = {k: [[round(v*1000, 2) for v in a], b, c] for k, (a, b, c) in rigid.items()}
        _n = lambda x: json.loads(json.dumps(x))
        if _n(R['rigid']) != _n(rev['rigid']): raise RuntimeError('rigid list differs from the review - nothing changed')
        shutil.copy2(MAIN, BK)
        if _md5(BK) != BASE: raise RuntimeError('backup md5 mismatch')
        moved = {}
        for n in SKINS:
            ob = D.objects.get(n)
            if ob is None or ob.type != 'MESH': continue
            co, M, W = world_co(ob); Dv, dr, depth = field(W)
            co2 = co + Dv @ np.linalg.inv(M[:3, :3]).T; ob.data.vertices.foreach_set('co', co2.ravel()); ob.data.update()
            moved[n] = [int((np.abs(dr) > 5e-5).sum()), round(float(dr.max())*1000, 2), round(float(dr.min())*1000, 2)]
        for n, (d, _, _) in rigid.items():
            ob = D.objects[n]; ob.location = ob.location + Vector(d)
        D.objects['FUS_Fuselage']['nd5'] = 'NS5 nose fix 2026-10-21 (field _ns5_field.json 564f69cd)'
        R['moved'] = moved; R['match_review'] = _n(moved) == _n(rev['moved'])
        if not R['match_review']: raise RuntimeError('moved vertices differ from the review - NOT saved (File > Revert)')
        bpy.ops.wm.save_mainfile()
        R['md5_after'] = _md5(MAIN); R['size'] = os.path.getsize(MAIN); R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['sec'] = round(time.time() - R.pop('t0'), 1)
    json.dump(R, open(OUT, 'w'), indent=1, default=str)
    return None
bpy.app.timers.register(_run, first_interval=0.2)

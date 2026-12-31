# Landing-light AO patch (2026-10-21): FUS_Fuselage faces that are completely hidden inside the belly fairing / behind the landing-light
# well + lens but were left IN PLACE in the r5 UV template (the r5 envelope did not include the landing-light parts) share texels with the
# visible belly fairing -> dark stair patches round each lens in bakes.  Move them (UV_TEX only, nothing else) to the hidden-pack scale
# 1/8 in the free band (v 0.186-0.495): LH cluster at (0.020, 0.300), RH at (0.040, 0.300).
# Selection: region STA 7.9-9.7, |BL| > 0.4, WL < 2.05; UV still full size (> 12 px at 8K) and in the side templates (v > 0.495); EVERY corner + the centre
# covered from outside along the section radius by FUS_BellyQuad or a LIGHT_Landing* part (ray within 0.6 m) - same idea as the r5 envelope.
#   review (background, saves a COPY):  blender -b <main.blend> --python _llp_patch.py -- review <out_dir>
#   apply (live UI Blender, after the author's OK):  g = {'MODE': 'apply', 'REVIEW': <review json>}; exec(open(p).read(), g)  (timer; guards)
import bpy, bmesh, sys, os, json, hashlib, shutil, time, traceback, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MAIN = r"C:\dev\do328jet_model\DO328JET_Exterior.blend"; BASE = 'b9b4007a'
BK = r"C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_llp.blend"
TARGET = {1: (0.020, 0.300), -1: (0.040, 0.300)}; SCALE = 1.0 / 8.0
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def select_and_move(D):
    sc = bpy.context.scene; f0 = sc.frame_current; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    def bvh(names):
        bm = bmesh.new()
        for n in names:
            o = D.objects.get(n)
            if o is None: continue
            oe = o.evaluated_get(dg); me = oe.to_mesh(); t = bmesh.new(); t.from_mesh(me); oe.to_mesh_clear(); t.transform(o.matrix_world)
            vs = [bm.verts.new(v.co) for v in t.verts]
            for f in t.faces:
                try: bm.faces.new([vs[v.index] for v in f.verts])
                except ValueError: pass
            t.free()
        tr = BVHTree.FromBMesh(bm); bm.free(); return tr
    LAMP = sorted(o.name for o in D.objects if o.name.startswith('LIGHT_Landing'))
    TB = bvh(['FUS_BellyQuad']); TL = bvh(LAMP)
    def crossings(p, d):
        n = 0; q = p.copy()
        for _ in range(64):
            h = TB.ray_cast(q, d, 50.0)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-5
        return n
    def inside(p): return crossings(p, Vector((0, 0, -1))) % 2 == 1 and crossings(p, Vector((1 if p.x >= 0 else -1, 0, 0))) % 2 == 1
    def belly(p):                                   # radial ray from the skin point hits the belly fairing (the fairing has the lamp hole, so no parity test)
        n = Vector((p.x, 0, p.z - 2.5)).normalized(); h = TB.ray_cast(p + n * 0.001, n, 0.6); return h[0] is not None
    def lamp(p):
        n = Vector((p.x, 0, p.z - 2.5)).normalized(); h = TL.ray_cast(p + n * 0.001, n, 0.6); return h[0] is not None
    o = D.objects['FUS_Fuselage']; me = o.data; M = o.matrix_world; uvl = me.uv_layers['UV_TEX'].data
    sel = {1: [], -1: []}; why = {}
    for f in me.polygons:
        c = M @ f.center
        if not (7.9 < c.y < 9.7 and abs(c.x) > 0.4 and c.z < 2.05): continue
        u = np.array([tuple(uvl[li].uv) for li in f.loop_indices])
        if max(np.ptp(u[:, 0]), np.ptp(u[:, 1])) * 8192 <= 12: continue
        if u[:, 1].mean() < 0.495: continue                  # only faces in the side templates (the packed 'other' parts never overlap)
        pts = [M @ me.vertices[v].co for v in f.vertices] + [c]
        tags = ''.join('B' if belly(p) else ('L' if lamp(p) else '-') for p in pts)
        if '-' in tags: continue
        sel[1 if c.x > 0 else -1].append(f.index); why[f.index] = tags
    moves = {}
    for side, fl in sel.items():
        if not fl: continue
        loops = [li for fi in fl for li in me.polygons[fi].loop_indices]
        U = np.array([tuple(uvl[li].uv) for li in loops]); lo = U.min(0)
        new = np.array(TARGET[side]) + (U - lo) * SCALE
        moves[side] = (loops, U, new)
    sc.frame_set(f0)
    return sel, why, moves, LAMP
def apply_moves(D, moves):
    uvl = D.objects['FUS_Fuselage'].data.uv_layers['UV_TEX'].data
    for side, (loops, U, new) in moves.items():
        for li, uv in zip(loops, new): uvl[li].uv = (float(uv[0]), float(uv[1]))
    D.objects['FUS_Fuselage'].data.update()
def report(sel, why, moves, LAMP):
    return {'lamp_objs': LAMP, 'faces': {('L' if s == 1 else 'R'): v for s, v in sel.items()}, 'n': sum(len(v) for v in sel.values()),
            'tags': {str(k): v for k, v in why.items()},
            'uv_before_bbox': {('L' if s == 1 else 'R'): [m[1].min(0).round(5).tolist(), m[1].max(0).round(5).tolist()] for s, m in moves.items()},
            'uv_after_bbox': {('L' if s == 1 else 'R'): [m[2].min(0).round(5).tolist(), m[2].max(0).round(5).tolist()] for s, m in moves.items()}}
def skin_tri_uv(D):
    me = D.objects['FUS_Fuselage'].data; me.calc_loop_triangles(); uv = np.empty(len(me.loops) * 2); me.uv_layers['UV_TEX'].data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2); tl = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('loops', tl)
    return uv[tl.reshape(-1, 3)].astype(np.float32)
if '--' in sys.argv and sys.argv[sys.argv.index('--') + 1] == 'review':
    OUTD = sys.argv[sys.argv.index('--') + 2]; os.makedirs(OUTD, exist_ok=True); D = bpy.data
    before = skin_tri_uv(D); sel, why, moves, LAMP = select_and_move(D); apply_moves(D, moves); after = skin_tri_uv(D)
    np.savez_compressed(os.path.join(OUTD, 'llp_skin_tri_uv.npz'), before=before, after=after)
    R = report(sel, why, moves, LAMP); json.dump(R, open(os.path.join(OUTD, 'llp_review.json'), 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, 'DO328JET_review_llp.blend'), copy=True)
    print('LLP_REVIEW_DONE', R['n'])
elif globals().get('MODE') == 'apply':
    REVIEW = globals()['REVIEW']; OUT = os.path.join(os.path.dirname(REVIEW), 'llp_apply_result.json')
    def _run():
        R = {'t0': time.time()}
        try:
            D = bpy.data
            if os.path.normcase(D.filepath) != os.path.normcase(MAIN): raise RuntimeError('open file is not the main file')
            if D.is_dirty: raise RuntimeError('main file has unsaved changes')
            if not _md5(MAIN).startswith(BASE): raise RuntimeError('main file md5 drift')
            if os.path.exists(BK): raise RuntimeError('backup exists: ' + BK)
            rev = json.load(open(REVIEW))
            sel, why, moves, LAMP = select_and_move(D); rr = report(sel, why, moves, LAMP)
            if rr['faces'] != rev['faces'] or rr['uv_after_bbox'] != rev['uv_after_bbox']: raise RuntimeError('selection differs from the review - nothing changed')
            shutil.copy2(MAIN, BK)
            if not _md5(BK).startswith(BASE): raise RuntimeError('backup md5 mismatch')
            apply_moves(D, moves); D.objects['FUS_Fuselage']['llp'] = 'landing-light UV patch 2026-10-21 (%d faces to the hidden pack)' % rr['n']
            bpy.ops.wm.save_mainfile(); R['md5_after'] = _md5(MAIN); R['n'] = rr['n']; R['ok'] = True
        except Exception:
            R['err'] = traceback.format_exc()[-3000:]
        R['sec'] = round(time.time() - R.pop('t0'), 1); json.dump(R, open(OUT, 'w'), indent=1); return None
    bpy.app.timers.register(_run, first_interval=0.2)

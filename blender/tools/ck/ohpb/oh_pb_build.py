# DO328JET overhead switch-light bezels "ohpb" (2026-10-22, the author: "check the overhead panel references in our folder. I think the bezel
# around the buttons needs the same slimming treatment as the panel ones" = the v0.89 main-panel 'thin21' treatment, _pb2b_build.py).
# The 69 overhead switch-lights (cap 16.3 x 15.1, unit 20.3 x 19.6): the raised 3.0 mm bezel ring (M_OH_Bezel island in the OH_<panel>
# mesh, 2-2.5 mm wide top + chamfer) is replaced by a 1.0 mm frame 0.8 mm proud at the same 20.3 x 19.6 outside, a dark back plate fills
# the frame opening, and the cap grows to 17.9 x 17.2 (same z, same materials; legends / lit twins / clicks unchanged).
#   mode 'dark'   : frame all M_OH_Bezel (as the main panel)
#   mode 'silver' : the frame's outer bevel in M_OH_BezelSilver (the thin light outline the overhead photos show)
# usage: blender -b <main.blend> --factory-startup --python oh_pb_build.py -- <out.blend> <mode>
import bpy, bmesh, sys, os, json, math, hashlib, traceback
import numpy as np
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; MODE = a[1] if len(a) > 1 else 'dark'
SCR = r"C:\dev\do328jet\blender"; G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
rr_loop, ring_loft, loft, prism, mat = G_['rr_loop'], G_['ring_loft'], G_['loft'], G_['prism'], G_['mat']
D = bpy.data; R = {'mode': MODE, 'panels': {}, 'warn': []}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
OUTER = (10.15, 9.80, 1.3); TOPO = (9.80, 9.45, 1.1); INNER = (9.15, 8.80, 1.0); CAP = (8.95, 8.60, 0.9)
try:
    R['base_md5'] = md5(D.filepath)
    caps = []
    for o in D.objects:
        if o.type != 'MESH' or not o.data.materials or not o.parent or not o.parent.name.startswith('OH_'): continue
        if not any(m and m.name == 'M_OH_CapBody' for m in o.data.materials): continue
        Q = np.array([tuple(v.co) for v in o.data.vertices]); w, h = (Q[:, 0].max() - Q[:, 0].min()) * 1000, (Q[:, 1].max() - Q[:, 1].min()) * 1000
        if abs(w - 16.3) > 0.2 or abs(h - 15.1) > 0.2: continue
        Rm = o.parent.matrix_world.inverted() @ o.matrix_world
        d3 = Rm.to_3x3() - Matrix.Identity(3)
        if max(abs(d3[i][j]) for i in range(3) for j in range(3)) > 1e-4:
            R['warn'].append('rotated cap ' + o.name); continue
        caps.append((o, Rm.translation.copy()))
    R['caps'] = len(caps)
    bez_s = D.materials.get('M_OH_BezelSilver')
    for pnl in sorted({o.parent for o, _ in caps}, key=lambda p: p.name):
        me = pnl.data
        if me.users > 1: raise RuntimeError(pnl.name + ' mesh shared')
        names = [m.name if m else '' for m in me.materials]
        bi = names.index('M_OH_Bezel')
        if 'M_OH_Back' not in names: me.materials.append(D.materials['M_OH_Back']); names.append('M_OH_Back')
        if MODE == 'silver' and 'M_OH_BezelSilver' not in names: me.materials.append(bez_s); names.append('M_OH_BezelSilver')
        mback = names.index('M_OH_Back'); msil = names.index('M_OH_BezelSilver') if MODE == 'silver' else bi
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        faces = [f for f in bm.faces if f.material_index == bi]; par = {}
        def fnd(x):
            while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
            return x
        for f in faces:
            vs = [v.index for v in f.verts]
            for v in vs[1:]: par[fnd(v)] = fnd(vs[0])
        isl = {}
        for f in faces: isl.setdefault(fnd(f.verts[0].index), []).append(f)
        info = [(k, fs, np.array([tuple(v.co) for f in fs for v in f.verts])) for k, fs in isl.items()]
        dead = []; done = 0; newf = []
        for o, c in [(o, c) for o, c in caps if o.parent == pnl]:
            hit = [(k, fs) for k, fs, P in info if P[:, 0].min() < c.x < P[:, 0].max() and P[:, 1].min() < c.y < P[:, 1].max()
                   and abs((P[:, 0].max() - P[:, 0].min()) * 1000 - 20.3) < 0.3 and abs((P[:, 1].max() - P[:, 1].min()) * 1000 - 19.6) < 0.3]
            if len(hit) != 1: R['warn'].append('%s: %d rings' % (o.name, len(hit))); continue
            dead += hit[0][1]
            T = Matrix.Translation(c)
            V, F, _ = ring_loft([(rr_loop(*OUTER, 4), -0.4), (rr_loop(*OUTER, 4), 0.45), (rr_loop(*TOPO, 4), 0.8),
                                 (rr_loop(*INNER, 4), 0.8), (rr_loop(*INNER, 4), -0.4)], 'B')
            n = len(rr_loop(*OUTER, 4)); vs = [bm.verts.new(T @ Vector(v)) for v in V]
            for i, fc in enumerate(F):
                f = bm.faces.new([vs[j] for j in fc]); f.smooth = False
                f.material_index = msil if (i // n) == 1 else bi; newf.append(f)   # band 1 = the outer bevel (0.45 -> 0.8)
            V2, F2, _ = loft([(rr_loop(*INNER, 4), -0.2), (rr_loop(*INNER, 4), 0.3)], True, True, ('B', 'B', 'B'))
            vs2 = [bm.verts.new(T @ Vector(v)) for v in V2]
            for fc in F2:
                f = bm.faces.new([vs2[j] for j in fc]); f.smooth = False; f.material_index = mback; newf.append(f)
            done += 1
        bmesh.ops.delete(bm, geom=list({f for f in dead}), context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=[f for f in newf if f.is_valid])
        bm.to_mesh(me); bm.free(); me.update()
        R['panels'][pnl.name] = {'rings': done, 'faces_removed': len(dead), 'faces': len(me.polygons)}
    # bigger caps (shared meshes handled once)
    newm = {}
    for o, c in caps:
        if o.data.name not in newm:
            cm = G_['MB'](); G_['Acc'](G_['I4'], cm).add(prism(rr_loop(*CAP, 3), -2.0, 3.6, bev=0.35, nb=2, mats=('M_OH_CapBody', 'M_OH_CapBody', 'M_OH_Lens')), True)
            cme = D.meshes.new(o.data.name + '_ohpb'); cme.from_pydata(cm.v, [], cm.f); cme.update()
            nms = []
            for n_ in cm.m:
                if n_ not in nms: nms.append(n_)
            for n_ in nms: cme.materials.append(mat(n_))
            cme.polygons.foreach_set('material_index', [nms.index(n_) for n_ in cm.m]); cme.polygons.foreach_set('use_smooth', cm.s)
            b2 = bmesh.new(); b2.from_mesh(cme); bmesh.ops.recalc_face_normals(b2, faces=b2.faces); b2.to_mesh(cme); b2.free()
            cme.set_sharp_from_angle(angle=math.radians(40.0)); newm[o.data.name] = cme
        old = o.data; o.data = newm[old.name]; o['ohpb'] = MODE
    R['cap_meshes'] = len(newm); R['ok'] = not R['warn'] or all('rings' not in w for w in R['warn'])
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT)
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('OHPB_DONE', R.get('ok'), R.get('err', '')[-300:])

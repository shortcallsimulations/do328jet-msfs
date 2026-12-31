# Door-area pass r4a (2026-11-17, the author: FASTEN SEAT BELT "Switch to r3"): the r2 symbol in the lit FSB nodes (FA sign + PSUs) and the
# unlit grey PSU prints (CAB_PSU + layout variants CAB_LayA-D) -> r3 (fsb_r3.json, our own drawing laid out like the real lens: hands from
# the upper corners, belt across, buckle in the centre).  Same plane / centre / WIDTH as r2 (= the old symbol width); r3 is 19 % taller.
# Instances are recovered from the r2 geometry itself (12 polygons per instance; centre / scale from the r2 bbox in the r1 frame).
# Fingerprint check: nothing else changes.  Review copy only (main never saved).
#   blender -b <main.blend> --python dr_build4.py -- <fsb_r2.json> <fsb_r3.json> <out.blend> <report.json>
import bpy, bmesh, sys, os, json, time, hashlib, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; F2, F3, OUT, REP = a[:4]
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
R = {'t0': time.strftime('%H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['src_md5'] = md5f(D.filepath); R['main_md5'] = R['src_md5']
def fp(o):
    if o.type != 'MESH': return (o.type, tuple(round(x, 5) for r in o.matrix_world for x in r))
    me = o.data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    return (len(me.vertices), len(me.polygons), hashlib.md5(np.round(co, 5).tobytes()).hexdigest(), tuple(s.material.name if s.material else '' for s in o.material_slots),
            tuple(round(x, 5) for r in o.matrix_world for x in r))
LIT = ['CAB_FA_INFO_FSB', 'CAB_PSU_LitFSB_L', 'CAB_PSU_LitFSB_LA', 'CAB_PSU_LitFSB_LB', 'CAB_PSU_LitFSB_LC', 'CAB_PSU_LitFSB_LD', 'CAB_PSU_LitFSB_R']
UNLIT = [n for n in ('CAB_PSU', 'CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD') if n in D.objects]
CHANGED = set(LIT) | set(UNLIT)
FP0 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in CHANGED}
S2 = json.load(open(F2)); S3 = json.load(open(F3)); P3 = [np.array(p, float) for p in S3['polys']]
B2 = S2['bbox']; B3 = S3['bbox']; W2 = B2[2] - B2[0]; W3 = B3[2] - B3[0]
def islands(me):
    par = list(range(len(me.vertices)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            x, y = f(vs[0]), f(v)
            if x != y: par[x] = y
    g = {}
    for p in me.polygons: g.setdefault(f(p.vertices[0]), []).append(p.index)
    return list(g.values())
def frame(n, Q):
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c); nrm = vt[2]
    if n == 'CAB_FA_INFO_FSB': nrm = nrm if nrm[1] > 0 else -nrm
    else: nrm = nrm if nrm[2] < 0 else -nrm
    rt = np.array([-1.0, 0.0, 0.0]); rt = rt - nrm * (rt @ nrm); rt /= np.linalg.norm(rt); up = np.cross(nrm, rt)
    return c, nrm, rt, up
INST = {}; R['lit'] = {}
for n in LIT:
    o = D.objects[n]; me = o.data; M = o.matrix_world; Mi = M.inverted()
    if me.users != 1: R['problems'].append(n + ' mesh shared'); continue
    W = np.array([(M @ v.co)[:] for v in me.vertices]); isl = islands(me)
    cen = np.array([W[sorted({v for fi in fl for v in me.polygons[fi].vertices})].mean(0) for fl in isl])
    left = list(range(len(isl))); groups = []
    while left:                                                       # cluster islands within 3 cm of a seed
        k = left[0]; g = [j for j in left if np.linalg.norm(cen[j] - cen[k]) < 0.035]; groups.append(g); left = [j for j in left if j not in g]
    inst = []
    for g in groups:
        vi = sorted({v for j in g for fi in isl[j] for v in me.polygons[fi].vertices}); Q = W[vi]
        c0, nrm, rt, up = frame(n, Q); px = (Q - c0) @ rt; py = (Q - c0) @ up
        s2 = (px.max() - px.min()) / W2
        c = c0 + rt * ((px.max() + px.min()) / 2 - s2 * (B2[0] + B2[2]) / 2) + up * ((py.max() + py.min()) / 2 - s2 * (B2[1] + B2[3]) / 2)
        inst.append({'c': c, 'n': nrm, 'rt': rt, 'up': up, 'width': s2 * W2, 'islands': len(g), 'h2': float(py.max() - py.min())})
    INST[n] = inst
    bm = bmesh.new()
    for it in inst:
        s3 = it['width'] / W3
        for poly in P3:
            vs = [bm.verts.new(Mi @ Vector((it['c'] + it['rt'] * (x * s3) + it['up'] * (y * s3)).tolist())) for x, y in poly]
            f = bm.faces.new(vs); f.material_index = 0; f.normal_update()
            if (M.to_3x3() @ f.normal).dot(Vector(it['n'].tolist())) < 0: f.normal_flip()
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    me.clear_geometry(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.material_index = 0; p.use_smooth = False
    o['fsb_r3'] = 'door-area pass r4a 2026-11-17 (the author: "Switch to r3"): FASTEN SEAT BELT symbol r3 (own drawing, hands from the upper corners), same plane / centre / width as r2'
    R['lit'][n] = {'instances': len(inst), 'islands_per': sorted({i['islands'] for i in inst}), 'width_cm': sorted({round(i['width'] * 100, 2) for i in inst}),
                   'h2_cm': sorted({round(i['h2'] * 100, 2) for i in inst}), 'faces': len(me.polygons)}
# unlit twins
PSU_I = [it for n in LIT if n != 'CAB_FA_INFO_FSB' for it in INST.get(n, [])]
R['unlit'] = {}
for un in UNLIT:
    o = D.objects[un]; me = o.data; M = o.matrix_world; Mi = M.inverted()
    if me.users != 1: R['problems'].append(un + ' mesh shared'); continue
    W = np.array([(M @ v.co)[:] for v in me.vertices]); isl = islands(me)
    used = set(); kill = set(); adds = []; seen = []
    for it in PSU_I:
        if any(np.linalg.norm(it['c'] - c_) < 0.002 for c_ in seen): continue
        hw = it['width'] / 2 + 0.0015; s2 = it['width'] / W2; y0, y1 = B2[1] * s2 - 0.0015, B2[3] * s2 + 0.0015
        mem = []
        for k, fl in enumerate(isl):
            if k in used: continue
            vi = sorted({v for fi in fl for v in me.polygons[fi].vertices}); Q = W[vi] - it['c']
            al = Q @ it['n']; px = Q @ it['rt']; py = Q @ it['up']
            if np.abs(al).max() < 0.003 and np.abs(px).max() <= hw and py.min() >= y0 and py.max() <= y1: mem.append(k)
        if not mem: continue
        if len(mem) != 12: R['problems'].append('%s: twin at %s has %d islands (12 expected)' % (un, np.round(it['c'], 3).tolist(), len(mem))); continue
        fl0 = [fi for k in mem for fi in isl[k]]; mi = me.polygons[fl0[0]].material_index
        nsum = sum((M.to_3x3() @ me.polygons[fi].normal for fi in fl0), Vector()); sgn = 1.0 if nsum.dot(Vector(it['n'].tolist())) >= 0 else -1.0
        off = float(np.mean([(W[v] - it['c']) @ it['n'] for fi in fl0 for v in me.polygons[fi].vertices]))
        for k in mem: used.add(k); kill.update(isl[k])
        seen.append(it['c']); adds.append((it, off, mi, sgn))
    if not adds: R['unlit'][un] = {'twins': 0}; continue
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(kill)], context='FACES')
    newf = []
    for it, off, mi, sgn in adds:
        s3 = it['width'] / W3; c0 = it['c'] + it['n'] * off
        for poly in P3:
            vs = [bm.verts.new(Mi @ Vector((c0 + it['rt'] * (x * s3) + it['up'] * (y * s3)).tolist())) for x, y in poly]
            f = bm.faces.new(vs); f.material_index = mi; f.normal_update()
            if (M.to_3x3() @ f.normal).dot(Vector(it['n'].tolist())) * sgn < 0: f.normal_flip()
            newf.append(f)
    tri = bmesh.ops.triangulate(bm, faces=newf, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    for f in tri['faces']: f.smooth = False
    bm.to_mesh(me); bm.free(); me.update()
    o['fsb_r3'] = 'door-area pass r4a 2026-11-17: the unlit (grey) FASTEN SEAT BELT prints follow the r3 drawing'
    R['unlit'][un] = {'twins': len(adds), 'faces_removed': len(kill), 'offsets_mm': sorted({round(x[1] * 1000, 2) for x in adds})}
n_lit = len(PSU_I); n_un = sum(v.get('twins', 0) for v in R['unlit'].values()); R['psu_lit'] = n_lit; R['psu_unlit'] = n_un
if n_un < n_lit - 1: R['problems'].append('unlit prints replaced %d for %d lit PSU symbols' % (n_un, n_lit))
FP1 = {o.name: fp(o) for o in D.objects if o.library is None and o.name not in CHANGED}
diff = [k for k in FP0 if FP0[k] != FP1.get(k)]
if diff: R['problems'].append('other objects changed: ' + ', '.join(diff[:8]))
R['n_checked'] = len(FP0)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['out_md5'] = md5f(OUT)
json.dump({'ok': not R['problems'], 'err': '; '.join(R['problems']), 'base_md5': R['main_md5'], 'new_md5': R['out_md5']}, open(OUT + '.json', 'w'), indent=1)
json.dump(R, open(REP, 'w'), indent=1); print('DR_BUILD4_DONE', R['problems'])

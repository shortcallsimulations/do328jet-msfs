# DO328JET crew seat rails: splay 4.6 -> ANGLE deg (2026-10-22, the author: "Let's go about 2°" after the TMJ check - TMJ 25-8: angled tracks,
# seat moves back and sideways together; the fire-gloves end view shows one fitting per rail -> a small angle).
# CKPT_SeatTracks_L / _R: each rail (body + slot + 12 hole islands) is turned about the rail's own mid point (plan, about Z) so the aft end
# stays outboard but at ANGLE deg.  Rail mid points (and so the seat position) unchanged.  Nothing else changes.
# usage: blender -b <main.blend> --factory-startup --python seat_rails_bg.py -- <out.blend> [angle_deg=2.0]
import bpy, bmesh, sys, os, json, math, hashlib, traceback
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; ANG = float(a[1]) if len(a) > 1 else 2.0
D = bpy.data; R = {'angle_deg': ANG, 'objects': {}}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def islands(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        out.append(comp)
    bm.free(); return out
try:
    R['base_md5'] = md5(D.filepath)
    for sd, sg in (('L', 1.0), ('R', -1.0)):
        o = D.objects['CKPT_SeatTracks_' + sd]; me = o.data
        if me.users != 1: raise RuntimeError(o.name + ' mesh is shared')
        if o.animation_data and o.animation_data.action: raise RuntimeError(o.name + ' is animated')
        if abs(o.rotation_euler.z) > 1e-9 or any(abs(s - 1) > 1e-9 for s in o.scale): raise RuntimeError(o.name + ' has rotation / scale')
        V = np.array([tuple(v.co) for v in me.vertices]); isl = islands(me)
        mid_x = np.median(V[:, 0]); rails = {}
        for c in isl: rails.setdefault('in' if V[c, 0].mean() * sg < mid_x * sg else 'out', []).append(c)
        rs = {}
        for k, cs in rails.items():
            body = [c for c in cs if np.ptp(V[c, 1]) > 0.2]
            P = V[sorted({i for c in body for i in c})]
            xy = P[:, :2] - P[:, :2].mean(0); w, vec = np.linalg.eigh(xy.T @ xy); ax = vec[:, -1]
            if ax[1] < 0: ax = -ax
            cur = math.degrees(math.atan2(ax[0], ax[1]))               # + = x grows going aft
            want = sg * ANG; th = math.radians(cur - want)              # rotate about Z by +th turns the aft direction toward -x
            cx, cy = P[:, 0].mean(), P[:, 1].mean(); c_, s_ = math.cos(th), math.sin(th)
            idx = sorted({i for c in cs for i in c})
            for i in idx:
                x, y = V[i, 0] - cx, V[i, 1] - cy
                me.vertices[i].co.x = cx + x * c_ - y * s_; me.vertices[i].co.y = cy + x * s_ + y * c_
            rs[k] = {'islands': len(cs), 'verts': len(idx), 'angle_before': round(cur, 3), 'centre': [round(cx, 4), round(cy, 4)]}
        me.update()
        V2 = np.array([tuple(v.co) for v in me.vertices])
        for k, cs in rails.items():
            body = [c for c in cs if np.ptp(V2[c, 1]) > 0.2]; P = V2[sorted({i for c in body for i in c})]
            xy = P[:, :2] - P[:, :2].mean(0); w, vec = np.linalg.eigh(xy.T @ xy); ax = vec[:, -1]
            if ax[1] < 0: ax = -ax
            rs[k]['angle_after'] = round(math.degrees(math.atan2(ax[0], ax[1])), 3); rs[k]['centre_after'] = [round(P[:, 0].mean(), 4), round(P[:, 1].mean(), 4)]
        o['detail'] = "Angled seat rails (TMJ 25-8: angled tracks, seat moves back and sideways together), STA 3.81-4.12, %.1f deg aft-outboard (the author 2026-10-22: about 2 deg; the fire-gloves end view shows one fitting per rail)" % ANG
        o['rail_deg'] = ANG; R['objects'][o.name] = rs
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT); R['new_md5'] = md5(OUT); R['ok'] = True
    else: raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('SEAT_RAILS_DONE', R.get('ok'), R.get('err', '')[-300:])

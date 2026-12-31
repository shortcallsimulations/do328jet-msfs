
import bpy, bmesh, math, hashlib, json, os
from mathutils import Vector, Matrix
D = bpy.data; mm = 0.001
PLATES = ['CKPT_PED_AUDIO_L', 'CKPT_PED_AUDIO_R', 'CKPT_PED_SELECT', 'CKPT_PED_BLANK_C', 'CKPT_PED_BLANK_L', 'CKPT_PED_BLANK_R1', 'CKPT_PED_BLANK_R2',
          'CKPT_PED_BLANK_R3', 'CKPT_PED_BLANK_R4', 'CKPT_PED_ELT', 'CKPT_PED_ENGM_R', 'CKPT_PED_TEST_L', 'CKPT_PED_TESTAB', 'CKPT_PED_TREND',
          'CKPT_PED_TRIM', 'CKPT_PED_CDU']
HEADM = {'M_PedDzus', 'M_PedScrew', 'M_PedKnob'}
# v0.85 r2 (the author: 'I actually think the pedestal dzus sit straight up and down'; freddiesflightreviews pedestal shot): slots fore-aft
# along the pedestal = world Y projected on each head plane (r1 was world X, athwartships)
TGT = Vector((0, 1, 0))
def seed_angle(key, span):
    h = int(hashlib.md5(key.encode()).hexdigest()[:8], 16)
    return (h % 100000) / 100000.0 * span
def comps_of(bm, ok):
    seen = {}; out = []
    for f in bm.faces:
        if f.index in seen or not ok(f): continue
        cid = len(out); st = [f]; seen[f.index] = cid; comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and ok(h): seen[h.index] = cid; st.append(h)
        out.append(comp)
    return out, seen
def run(apply):
    LOG = {'plates': {}, 'errors': [], 'n': 0}
    for nm in PLATES:
        o = D.objects.get(nm)
        if o is None: LOG['errors'].append('missing ' + nm); continue
        me = o.data; mats = [m.name if m else '' for m in me.materials]
        if 'M_PedSlot' not in mats: continue
        si = mats.index('M_PedSlot'); hidx = {i for i, m in enumerate(mats) if m in HEADM}
        mw = o.matrix_world; mwi = mw.inverted(); NR = mwi.to_3x3().transposed()
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
        W = {v.index: mw @ v.co for v in bm.verts}
        wn = lambda f: (NR @ f.normal).normalized()
        # plate normal: area-weighted dominant world normal (5 deg bins)
        hist = {}
        for f in bm.faces:
            n = wn(f); k = (round(n.x * 12), round(n.y * 12), round(n.z * 12)); a = f.calc_area()
            s = hist.setdefault(k, [0.0, Vector()]); s[0] += a; s[1] += n * a
        Np = max(hist.values(), key=lambda s: s[0])[1].normalized()
        slots, _ = comps_of(bm, lambda f: f.material_index == si)
        heads, _ = comps_of(bm, lambda f: f.material_index in hidx)
        hc = []
        for c in heads:
            P = [W[v.index] for f in c for v in f.verts]; ext = max((max(p[i] for p in P) - min(p[i] for p in P)) for i in range(3))
            if ext <= 12 * mm: hc.append(sum(P, Vector()) / len(P))
        allc, cid = comps_of(bm, lambda f: True)
        cands = []
        for isl in slots:
            if len(isl) > 24: continue
            vs = list({v for f in isl for v in f.verts}); P = [W[v.index] for v in vs]; cen = sum(P, Vector()) / len(P)
            best = max(isl, key=lambda f: abs(wn(f).dot(Np)))
            n = wn(best) if abs(wn(best).dot(Np)) > math.cos(math.radians(20)) else Np.copy()
            if n.dot(Np) < 0: n = -n
            e1 = (Vector((1, 0, 0)) - n * n.x); e1 = e1.normalized() if e1.length > 1e-6 else (Vector((0, 1, 0)) - n * n.y).normalized(); e2 = n.cross(e1)
            q = [((p - cen).dot(e1), (p - cen).dot(e2)) for p in P]
            sxx = sum(a * a for a, b in q); syy = sum(b * b for a, b in q); sxy = sum(a * b for a, b in q)
            th = 0.5 * math.atan2(2 * sxy, sxx - syy); u = (math.cos(th), math.sin(th)); w = (-u[1], u[0])
            Lu = max(a * u[0] + b * u[1] for a, b in q) - min(a * u[0] + b * u[1] for a, b in q)
            Lw = max(a * w[0] + b * w[1] for a, b in q) - min(a * w[0] + b * w[1] for a, b in q)
            near = [h for h in hc if ((h - cen) - n * (h - cen).dot(n)).length < 1.5 * mm and abs((h - cen).dot(n)) < 3 * mm]
            ok = 4.0 * mm <= Lu <= 10.5 * mm and Lw <= 1.8 * mm and Lu >= 3 * max(Lw, 0.2 * mm) and bool(near)
            cands.append({'isl': isl, 'cen': cen, 'n': n, 'e1': e1, 'e2': e2, 'th': th, 'Lu': Lu, 'Lw': Lw, 'ok': ok, 'near': bool(near)})
        good = sorted([c for c in cands if c['ok']], key=lambda c: (round(c['cen'].x, 4), round(c['cen'].y, 4), round(c['cen'].z, 4)))
        rep = []
        tx = TGT.copy()                                                   # target slot axis (world), projected on the head plane
        for k, c in enumerate(good):
            n, e1, e2 = c['n'], c['e1'], c['e2']
            t = tx - n * tx.dot(n); t.normalize()
            tgt = math.atan2(t.dot(e2), t.dot(e1)) + math.radians(seed_angle('%s#v085#%d' % (nm, k), 6.0) - 3.0)
            d = tgt - c['th']
            while d > math.pi / 2: d -= math.pi
            while d <= -math.pi / 2: d += math.pi
            # rotate the whole small part the slot belongs to (domed head with its cut slot), else the slot faces only
            comp = allc[cid[c['isl'][0].index]]
            CP = [W[v.index] for f in comp for v in f.verts]
            cext = max((max(p[i] for p in CP) - min(p[i] for p in CP)) for i in range(3))
            vs = list({v for f in comp for v in f.verts}) if cext <= 12 * mm else list({v for f in c['isl'] for v in f.verts})
            if apply and abs(d) > 1e-6:
                R = Matrix.Rotation(d, 3, n); cen = c['cen']
                for v in vs: v.co = mwi @ (cen + R @ (W[v.index] - cen))
            rep.append({'cen_mm': [round(x / mm, 1) for x in c['cen']], 'was_deg': round(math.degrees(c['th'] - math.atan2(t.dot(e2), t.dot(e1))), 1),
                        'turn_deg': round(math.degrees(d), 1), 'L_mm': round(c['Lu'] / mm, 2), 'W_mm': round(c['Lw'] / mm, 2), 'part_verts': len(vs), 'part_mm': round(cext / mm, 1)})
        rej = [{'cen_mm': [round(x / mm, 1) for x in c['cen']], 'L': round(c['Lu'] / mm, 2), 'W': round(c['Lw'] / mm, 2), 'near': c['near'], 'nf': len(c['isl'])} for c in cands if not c['ok']]
        if apply:
            bm.to_mesh(me); me.update()
        bm.free()
        LOG['plates'][nm] = {'aligned': rep, 'rejected_n': len(rej), 'rejected_near_head': [r for r in rej if r['near']][:8]}
        LOG['n'] += len(rep)
    return LOG

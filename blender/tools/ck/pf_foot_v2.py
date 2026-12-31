# DO328JET - A-post foot cleanup v2 (2026-10-17).  REVIEW tool: builds copies / new parts in collection CKREV_PF (cleared first), hidden
# after the build; the model is not changed.  APPLY=True swaps the reveal meshes in (old kept as <mesh>_pre_pf with a fake user) and links
# the new skirts into INT_Cockpit (guard: CKPT_PostFoot_L exists).
# the author (after v0.79): 'You can start working on that' - open item 'the A-post lining at its foot is still a bit crumpled'.
# Survey (pilot-eye zooms, id renders, ray fans, 3D face plots of everything in a 18 x 20 x 16 cm box round each post foot):
#   - the post lining (CKPT_Liner) is a 6.3 mm shell, its cockpit face a plate parallel to the windshield (normal ~(-0.50, 0.58, -0.64)),
#     ~3.5 cm wide; below WL ~2.89 the plate ends in an irregular cut and the gap to the glareshield end is filled by leftover faces at
#     odd angles (n-gons of 6-13 corners from earlier patch work) - the light shards;
#   - the side-window reveal strip (CKPT_Reveal_SideWin_<s>, face 6 + six small faces 0-5) runs down the post's outboard edge and its
#     bottom sticks out below the lining as a light fin;
#   - the squared end of the black glareshield rail shows under the post.
# v2 changes (both sides, mirror):
#   1  CKPT_PostFoot_<s> (new, M_CkLiner): the lining plate continued straight down its own slope from the clean part (v = VTOP on the
#      plate) to whatever it meets below (rail / end piece / sill), 0.8 mm in front of the plate, with a concave FLARE fillet out onto
#      it (UHQ photo: the lining runs down into the end piece with a smooth radius); covers the irregular cut, the patch faces and the
#      rail end;
#   2  CKPT_Reveal_SideWin_<s>: faces 0-5 (the little foot faces) removed and the long strip's bottom edge lifted to the skirt top (no
#      fin below the lining).
import bpy, bmesh, math
from mathutils import Vector
PFX = 'SW1_'; APPLY = globals().get('APPLY', False)
VTOP, NU, FLARE, NFL, OFF = 0.0, 9, 0.012, 6, 0.0008
REV_DEL = [0, 1, 2, 3, 4, 5]; REV_STRIP = 6
sc = bpy.context.scene
coll = bpy.data.collections.get('CKREV_PF') or bpy.data.collections.new('CKREV_PF')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and 'CKPT_PostFoot_L' in bpy.data.objects: raise RuntimeError('post foot already applied')
SKIP = ('GLASS', 'CUT', 'REF_', 'BAKE_', 'BP_', 'FUS_Wiper', 'LIVE_', 'CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB',
        'CKPT_CrewSeat', 'CKPT_HandMic', 'CKPT_MicHolder', 'SW1_')
L = bpy.data.objects['CKPT_Liner']; ML = L.matrix_world; N3 = ML.to_3x3()
hide = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(SKIP) or o.name == 'INT_EnvOccluder')]
state = [(o, o.hide_viewport) for o in hide]
try:
    for o in hide: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    for S, sg in (('L', 1.0), ('R', -1.0)):
        nref = Vector((-0.5 * sg, 0.58, -0.64)).normalized()
        up = Vector((0, 0, 1)); vdir = (up - nref * up.dot(nref)).normalized(); udir = vdir.cross(nref).normalized()
        O = Vector((0.76 * sg, 3.54, 2.90))
        # the plate: lining faces parallel to the windshield, facing the cockpit, in the post-foot box
        P = []
        for p in L.data.polygons:
            n = (N3 @ p.normal).normalized(); c = ML @ p.center
            if n.dot(nref) > 0.97 and 0.69 < abs(c.x) < 0.86 and 3.44 < c.y < 3.66 and 2.82 < c.z < 3.02:
                for i in p.vertices:
                    q = ML @ L.data.vertices[i].co - O
                    P.append((q.dot(udir), q.dot(vdir), q.dot(nref)))
        band = [t for t in P if -0.012 < t[1] < 0.035]
        if len(band) < 4: RV['notes'].append('%s: lining plate not found' % S); continue
        u0, u1 = min(t[0] for t in band), max(t[0] for t in band); w0 = sum(t[2] for t in band) / len(band)
        def W(u, v, w): return O + udir * u + vdir * v + nref * w
        def down_hit(p):
            d = -vdir; q = p
            for k in range(8):
                h, loc, nrm, idx, ob, mx = sc.ray_cast(dg, q, d, distance=0.20)
                if not h: return None
                if ob.name.startswith('CKPT_Reveal_SideWin_'): q = loc + d * 0.0005; continue
                if ob.name == 'CKPT_Liner':
                    n = (N3 @ ob.data.polygons[idx].normal).normalized() if idx < len(ob.data.polygons) else nrm
                    if abs(nrm.dot(nref)) > 0.95: q = loc + d * 0.0005; continue     # the plate / its back face
                return loc
            return None
        cols = []; lens = []
        for j in range(NU):
            u = u0 + (u1 - u0) * j / (NU - 1)
            top = W(u, VTOP, w0 + OFF)
            hit = down_hit(top)
            if hit is None: RV['notes'].append('%s: column %d no floor' % (S, j)); continue
            Lh = (top - hit).dot(vdir)
            r = min(FLARE, 0.45 * Lh)
            start = top - vdir * (Lh - r)
            ctr = start + nref * r
            pts = [top, start] + [ctr - nref * (r * math.cos(a)) - vdir * (r * math.sin(a)) for a in [math.pi / 2 * k / NFL for k in range(1, NFL + 1)]]
            pts.append(pts[-1] + nref * 0.003 - vdir * 0.0015)
            cols.append(pts); lens.append(Lh)
        if len(cols) < 3: continue
        nm = PFX + 'CKPT_PostFoot_' + S
        me = bpy.data.meshes.new(nm); NP = len(cols[0]); V = [p for c in cols for p in c]; F = []
        for j in range(len(cols) - 1):
            for k in range(NP - 1):
                F.append([j * NP + k, j * NP + k + 1, (j + 1) * NP + k + 1, (j + 1) * NP + k])
        me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(bpy.data.materials.get('M_CkLiner')); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        for f in bm.faces:
            if f.normal.dot(nref) < 0: f.normal_flip()
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        me.update()
        ob = bpy.data.objects.new(nm, me); coll.objects.link(ob)
        ob['review_of'] = 'CKPT_PostFoot_' + S; ob['target_coll'] = 'INT_Cockpit'
        ob['detail'] = ('A-post foot %s (pf_foot_v2, 2026-10-17): the lining plate continued down its own slope to the rail / end piece with a %d mm '
                        'concave fillet; hides the irregular cut, leftover patch faces and the rail end' % (S, FLARE * 1000))
        RV['made'].append(nm)
        RV['notes'].append('%s: plate %.1f cm wide, %d columns, skirt %.0f-%.0f mm' % (nm, (u1 - u0) * 100, len(cols), min(lens) * 1000, max(lens) * 1000))
        # side-window reveal: remove the little foot faces, lift the strip's bottom edge to the skirt top
        rn = 'CKPT_Reveal_SideWin_' + S
        if rn in bpy.data.objects:
            src = bpy.data.objects[rn]; c = src.copy(); c.data = src.data.copy(); c.name = PFX + rn; c.data.name = PFX + rn
            coll.objects.link(c); c['review_of'] = rn; RV['made'].append(c.name)
            Mr = c.matrix_world; Mri = Mr.inverted()
            bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
            strip = bm.faces[REV_STRIP]
            zt = (W(0, VTOP, w0)).z
            vs = sorted(strip.verts, key=lambda v: (Mr @ v.co).z)
            lo2, hi2 = vs[:2], vs[2:]
            for v in lo2:                                         # slide the two bottom corners up their long edges to the skirt top
                p = Mr @ v.co
                other = min(hi2, key=lambda h: ((Mr @ h.co) - p).length); q = Mr @ other.co
                if q.z > p.z and p.z < zt: v.co = Mri @ (p + (q - p) * ((zt - p.z) / (q.z - p.z)))
            kill = [bm.faces[i] for i in REV_DEL if i < len(bm.faces) and i != REV_STRIP]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(c.data); bm.free(); c.data.update()
            RV['notes'].append('%s: %d foot faces removed, strip bottom lifted to WL %.3f' % (rn, len(kill), zt))
finally:
    for o, h in state: o.hide_viewport = h

if APPLY:
    for n in list(RV['made']):
        c = bpy.data.objects[n]; tgt = c['review_of']; o = bpy.data.objects.get(tgt)
        if o is None:
            for cl in list(c.users_collection): cl.objects.unlink(c)
            bpy.data.collections[c.get('target_coll', 'INT_Cockpit')].objects.link(c)
            c.name = tgt; c.data.name = tgt; del c['review_of']; del c['target_coll']; c.hide_render = False; c.hide_viewport = False
            continue
        old = o.data; keep = old.name; old.name = keep + '_pre_pf'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep; bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV

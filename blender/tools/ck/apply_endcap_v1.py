# DO328JET - apply the glareshield end pieces v1 (2026-10-16, the author: "Go ahead and build the end piece").  IN THE SESSION ONLY - the saved
# .blend is untouched until the author OKs a save.  Needs endcap_v1.py run first (CKR_GSEarLo_<s>, CKR_GSEnd_<s> in CKREV_EndCap).
#   1. CKPT_GSEar_<s> <- CKR_GSEarLo_<s> (lower shelf + trim tube; the upper shelf and lip rail are now the end piece)
#   2. CKPT_GSEnd_<s> <- CKR_GSEnd_<s>, into INT_Glareshield next to the ear (custom props / modifiers as CKPT_GSEar_<s>)
#   3. CKPT_Glareshield: the strip outboard of the navy tongue (rings 87-100 LH / 0-13 RH, |BL| 0.615-0.81 along the windshield base)
#      becomes the end piece's light-grey LEDGE (M_CkLiner) - the photos have no navy / dark edge there
#   4. report CKPT_Liner vertices in front of an end piece face (they would poke through) - pushed behind with PUSH=True
#   5. (v1b) push every liner vertex under an end piece's face to 2 mm behind the solid (first review: liner z-fighting near the crest)
# exec(); result in APPLYEC.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
G_ = globals(); STEPS = set(G_.get('STEPS', [1, 2, 3, 4])); PUSH = G_.get('PUSH', False)
R = {}
def wset(o, i, p): o.data.vertices[i].co = o.matrix_world.inverted() @ p
if 1 in STEPS:
    for s in ('L', 'R'):
        src = bpy.data.objects['CKR_GSEarLo_'+s]; dst = bpy.data.objects['CKPT_GSEar_'+s]
        me = src.data.copy(); me.transform(dst.matrix_world.inverted() @ src.matrix_world); old = dst.data; dst.data = me
        me.name = 'CKPT_GSEar_'+s+'_ec1'; dst['detail'] = src.get('detail', '')
        bpy.data.objects.remove(src, do_unlink=True)
        if old.users == 0: bpy.data.meshes.remove(old)
    R['ear'] = 'replaced'
if 2 in STEPS:
    R['end'] = {}
    for s in ('L', 'R'):
        src = bpy.data.objects['CKR_GSEnd_'+s]; ear = bpy.data.objects['CKPT_GSEar_'+s]; nm = 'CKPT_GSEnd_'+s
        old = bpy.data.objects.get(nm)
        if old: bpy.data.objects.remove(old, do_unlink=True)
        src.name = nm; src.data.name = nm
        for c in list(src.users_collection): c.objects.unlink(src)
        for c in ear.users_collection: c.objects.link(src)
        for k in ear.keys():
            if k not in ('detail',) and not k.startswith('_'): src[k] = ear[k]
        for m in ear.modifiers:
            if m.type == 'WEIGHTED_NORMAL' and not src.modifiers.get(m.name):
                mm = src.modifiers.new(m.name, 'WEIGHTED_NORMAL'); mm.keep_sharp = m.keep_sharp; mm.weight = m.weight; mm.mode = m.mode
        R['end'][s] = dict(v=len(src.data.vertices), colls=[c.name for c in src.users_collection], mods=[m.name for m in src.modifiers])
    c = bpy.data.collections.get('CKREV_EndCap')
    if c and not c.objects: bpy.data.collections.remove(c)
if 3 in STEPS:
    o = bpy.data.objects['CKPT_Glareshield']; me = o.data; NR = 11
    if 'M_CkLiner' not in [m.name for m in me.materials]: me.materials.append(bpy.data.materials['M_CkLiner'])
    li = [m.name for m in me.materials].index('M_CkLiner'); gi = [m.name for m in me.materials].index('M_CkGlare'); n = 0; ng = 0
    nr = len(me.vertices)//NR
    NAVY_RINGS = G_.get('NAVY_RINGS', 0)          # v2: the first strip rings outboard of the tongue stay navy (the photo tip, |BL| to 0.645 = 3)
    for p in me.polygons:
        ri = min(p.vertices)//NR
        if ri >= nr-14 or ri <= 12:
            navy = (nr-14 <= ri < nr-14+NAVY_RINGS) or (12-NAVY_RINGS < ri <= 12)
            mi = gi if navy else li
            if p.material_index != mi:
                p.material_index = mi; n += 1; ng += navy
    me.update(); R['strip_faces_changed'] = n; R['strip_faces_navy'] = ng
if 4 in STEPS:
    dg = bpy.context.evaluated_depsgraph_get(); lin = bpy.data.objects['CKPT_Liner']; LM = lin.matrix_world; R['liner'] = {}
    for s in ('L', 'R'):
        e = bpy.data.objects['CKPT_GSEnd_'+s]; M = e.matrix_world; me = e.data
        T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
        inside = []; front = []
        for v in lin.data.vertices:
            w = LM @ v.co
            if not (0.45 < abs(w.x) < 0.90 and 3.10 < w.y < 3.60 and 2.65 < w.z < 2.95): continue
            loc, nrm, fi, d = T.find_nearest(w, 0.03)
            if loc is None: continue
            sd = (w-loc).dot(nrm)                                   # + = outside the solid on that face's side
            cab = Vector((0.40 if s == 'L' else -0.40, 3.90, 2.62))
            if sd < 0: inside.append(v.index)
            elif d < 0.003 and nrm.dot(cab-loc) > 0: front.append((v.index, loc, nrm))   # just in front of a cabin-side face
        moved = 0
        if PUSH:
            for vi, loc, nrm in front:
                wset(lin, vi, loc-nrm*0.004); moved += 1
            lin.data.update()
        R['liner'][s] = dict(inside=len(inside), near_front=len(front), moved=moved)
if 5 in STEPS:
    # liner behind each end piece: every CKPT_Liner vertex whose projection along the front's normal lands on the end piece's cabin-side
    # face and that sits less than (local thickness + 2 mm) behind it is moved to 2 mm behind the solid (never closer than 1 mm to the
    # skin) - no liner face can z-fight with or poke through the end piece
    dg = bpy.context.evaluated_depsgraph_get(); lin = bpy.data.objects['CKPT_Liner']; LM = lin.matrix_world; R['push2'] = {}
    oe = bpy.data.objects['FUS_Body'].evaluated_get(dg); fm = oe.to_mesh(); FM = oe.matrix_world
    SKB = BVHTree.FromPolygons([FM @ v.co for v in fm.vertices], [tuple(p.vertices) for p in fm.polygons]); oe.to_mesh_clear()
    for s in ('L', 'R'):
        e = bpy.data.objects['CKPT_GSEnd_'+s]; M = e.matrix_world; me = e.data
        cab = Vector((0.40 if s == 'L' else -0.40, 3.90, 2.62)); W = [M @ v.co for v in me.vertices]
        FR = [p for p in me.polygons if (M.to_3x3() @ p.normal).dot(cab-M @ p.center) > 0]
        BK = [p for p in me.polygons if (M.to_3x3() @ p.normal).dot(cab-M @ p.center) <= 0]
        TF = BVHTree.FromPolygons(W, [tuple(p.vertices) for p in FR]); TB = BVHTree.FromPolygons(W, [tuple(p.vertices) for p in BK])
        moved = 0
        for v in lin.data.vertices:
            w = LM @ v.co
            if not (0.45 < abs(w.x) < 0.90 and 3.10 < w.y < 3.60 and 2.65 < w.z < 2.95): continue
            loc, nrm, fi, d = TF.find_nearest(w, 0.05)
            if loc is None: continue
            sd = (w-loc).dot(nrm); lat = ((w-loc)-nrm*sd).length
            if lat > 0.002: continue                               # projects outside the face
            hb = TB.ray_cast(loc-nrm*0.0005, -nrm, 0.06)          # back face behind this point
            if hb[0] is None: continue
            th = (hb[0]-loc).length
            if sd > -(th+0.0015):
                q = loc-nrm*(th+0.002)
                hs = SKB.ray_cast(q+nrm*0.05, -nrm, 0.2)            # keep >= 1 mm inside the skin along the same line
                if hs[0] is not None and (hs[0]-loc).length < (q-loc).length+0.001: q = hs[0]+nrm*0.001
                wset(lin, v.index, q); moved += 1
        R['push2'][s] = moved
    lin.data.update()
bpy.context.view_layer.update()
APPLYEC = R

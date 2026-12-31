# DO328JET - A-post lining, windshield side (2026-10-16, the author: "keep working on the glareshield and a post").  UHQ photo, both sides
# symmetric: the light post lining ends further into the windshield than ours.  Photo edge rays -> the glass -> distance from the glass
# edge (reveal loop A): LH / RH 31 / 34 mm at WL 3.11, 38 / 40 at 3.04, 45 / 49 at 2.96, 23 / 23 off the corner diagonal (WL 2.88).  The glass outline is the exterior's (checked against exterior photos) - the lining covers the glass
# margin from inside.  Builds CKPT_PostFlange_<s>: a 1.7 mm slab lying 0.8-2.5 mm inside the windshield along its outboard (post) edge,
# from the top corner down the post, round the bottom corner and ~5 cm along the bottom edge (the flare into the end piece); width
# W linear in WL through (ZA, WA) and (ZB, WB) on the post, tapered to 0 at the top corner; below the post foot (v1c) the inner edge
# carries straight on down to the windshield base (square corner as in the photos): v1e = a plate on the glass plane PLATE_W wide
# outboard of that line, down to LEDGE_Z (our glass outline is chamfered there and the reveal has a gap at the post foot).  Cabin face: reveal material, the inner
# SEAL_W mm black (the glazing seal moves to the new glass edge); glass face / edges black (reads as frit from outside).  The old seal's
# faces along the widened part are removed (they sit on the jamb, perpendicular to the glass).
# exec() with optional WA, WB (mm), ZA, ZB, SEAL_W (mm), MAX_W (m), REMOVE=True (delete the flanges; the removed seal faces need File > Revert).
# Result in POSTFL.
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
G_ = globals()
WA = G_.get('WA', 32.0); ZA = G_.get('ZA', 3.111); WB = G_.get('WB', 47.0); ZB = G_.get('ZB', 2.958); W_CORNER = G_.get('W_CORNER', 21.0); SEAL_W = G_.get('SEAL_W', 9.0)
TOP_TAPER = G_.get('TOP_TAPER', 0.045); BOT_RUN = G_.get('BOT_RUN', 0.055); MAX_W = G_.get('MAX_W', 0.09); PLATE_W = G_.get('PLATE_W', 0.060); LEDGE_Z = G_.get('LEDGE_Z', 2.866); OFF_F = 0.0025; OFF_B = 0.0008
R = {}
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for s in ('L', 'R'): kill('CKPT_PostFlange_'+s)
if G_.get('REMOVE'):
    result = {'removed': True}
else:
    dg = bpy.context.evaluated_depsgraph_get()
    g = bpy.data.objects['GLASS_Cockpit']; ge = g.evaluated_get(dg); gm = ge.to_mesh(); GM = g.matrix_world
    GT = BVHTree.FromPolygons([GM @ v.co for v in gm.vertices], [tuple(p.vertices) for p in gm.polygons]); ge.to_mesh_clear()
    for sg, s in ((1.0, 'L'), (-1.0, 'R')):
        rev = bpy.data.objects['CKPT_Reveal_Windshield_'+s]; RM = rev.matrix_world
        A = [RM @ rev.data.vertices[i].co for i in range(38)]                 # loop A = glass edge (0 .. 37)
        O = sum(A, Vector())/len(A); CAB = Vector((sg*0.35, 3.90, 2.85))
        # edge chain: bottom edge v7 -> v8 -> v9 (corner) -> v10 .. v18 (post, up to the top corner)
        chain = [A[i] for i in range(7, 19)]
        Ls = [0.0]
        for a, b in zip(chain[:-1], chain[1:]): Ls.append(Ls[-1]+(b-a).length)
        L9 = Ls[2]; L18 = Ls[-1]                                              # arc length at the corner v9 / at the top corner
        n_ = int(L18/0.005)+1; pts = []
        for k in range(n_):
            sL = L18*k/(n_-1); j = min(len(Ls)-2, max(i for i in range(len(Ls)-1) if Ls[i] <= sL+1e-12))
            pts.append((sL, chain[j].lerp(chain[j+1], (sL-Ls[j])/max(1e-9, Ls[j+1]-Ls[j]))))
        L10 = Ls[3]                                                           # arc length at v10 (post foot, top of the corner diagonal)
        def wpost(z): return (WA+(ZA-z)*(WB-WA)/(ZA-ZB))/1000.0
        # pass 1: glass frame per sample (cabin-side surface plane, in-pane direction dv)
        fr_ = []
        for k, (sL, p) in enumerate(pts):
            pin = p+(O-p).normalized()*0.02; dr = (pin-CAB).normalized(); h = GT.ray_cast(CAB, dr, 3.0)
            if h[0] is None or (h[0]-pin).length > 0.03: fr_.append(None); continue
            gl, ng = h[0], h[1]
            if ng.dot(CAB-gl) < 0: ng = -ng
            pp = p-ng*(p-gl).dot(ng)
            t = (pts[min(k+1, n_-1)][1]-pts[max(k-1, 0)][1]).normalized()
            dv = ng.cross(t); dv = (dv-ng*dv.dot(ng)).normalized()
            if dv.dot(O-pp) < 0: dv = -dv
            fr_.append((pp, ng, dv))
        # v1c: square corner (photos) - below the post foot the flange's inner edge carries straight on down the post's inner line
        # until it meets the bottom edge, instead of following the glass outline's chamfer
        post = [(k, sL) for k, (sL, p) in enumerate(pts) if sL >= L10 and fr_[k] is not None]
        k10 = post[0][0]; k14 = min(post, key=lambda q: abs(q[1]-(L10+0.04)))[0]
        I10 = fr_[k10][0]+fr_[k10][2]*wpost(pts[k10][1].z); I14 = fr_[k14][0]+fr_[k14][2]*wpost(pts[k14][1].z); dI = (I10-I14).normalized()
        def width(k, sL, p):
            if sL >= L10: w = wpost(p.z)
            else: w = 0.0                                                     # below the post foot: the corner plate (v1e)
            if sL > L18-TOP_TAPER: q = max(0.0, (L18-sL)/TOP_TAPER); w *= q*q*(3-2*q)
            return max(0.0, w)
        cols = []; WS = []                                                    # per sample: [(front, back) x 5 across the width], w
        for k, (sL, p) in enumerate(pts):
            if fr_[k] is None: cols.append(None); WS.append(0.0); continue
            w = width(k, sL, p); WS.append(w)
            if w < 0.0015: cols.append(None); continue
            pp, ng, dv = fr_[k]
            sw = min(SEAL_W/1000.0, 0.5*w)
            fr = [0.0, 0.5*(w-sw), w-sw, w-0.5*sw, w]
            row = [(pp+dv*a+ng*OFF_F, pp+dv*a+ng*OFF_B) for a in fr]
            cols.append((row, w))
        # build the slab over each run of valid samples
        V = []; F = []; M = []; MATF = rev.data.materials[0].name if rev.data.materials else 'M_CkReveal'; BLK = 'M_SealRubber'
        runs = []; cur = []
        for c in cols:
            if c is None:
                if len(cur) > 1: runs.append(cur)
                cur = []
            else: cur.append(c)
        if len(cur) > 1: runs.append(cur)
        for run in runs:
            base = len(V)
            for row, w in run:
                for fv, bv in row: V += [fv, bv]                              # per sample: 5 x (front, back) = 10 verts
            nS = len(run)
            def vi(k, a, side): return base+k*10+a*2+side                    # side 0 front, 1 back
            for k in range(nS-1):
                for a in range(4):
                    F.append((vi(k, a, 0), vi(k+1, a, 0), vi(k+1, a+1, 0), vi(k, a+1, 0))); M.append(MATF if a < 2 else BLK)
                    F.append((vi(k, a+1, 1), vi(k+1, a+1, 1), vi(k+1, a, 1), vi(k, a, 1))); M.append(BLK)
                F.append((vi(k, 0, 1), vi(k+1, 0, 1), vi(k+1, 0, 0), vi(k, 0, 0))); M.append(BLK)   # outer edge wall
                F.append((vi(k, 4, 0), vi(k+1, 4, 0), vi(k+1, 4, 1), vi(k, 4, 1))); M.append(BLK)   # inner edge wall
            for k, rev_ in ((0, True), (nS-1, False)):                        # end caps
                for a in range(4):
                    f = (vi(k, a, 0), vi(k, a+1, 0), vi(k, a+1, 1), vi(k, a, 1))
                    F.append(tuple(reversed(f)) if rev_ else f); M.append(BLK)
        # v1e corner plate: below the post foot the photos' post edge carries straight on down to the windshield base (square corner);
        # our glass outline is chamfered there and the reveal has a gap, so a plate on the glass plane covers PLATE_W outboard of that line
        pp10, ng10, dv10 = fr_[k10]
        s_end = (I10.z-LEDGE_Z)/max(1e-6, -dI.z); NP = max(2, int(s_end/0.005)); base = len(V); sw = SEAL_W/1000.0
        for q in range(NP+1):
            s_ = s_end*q/NP; Ii = I10+dI*s_; Ii = Ii-ng10*(Ii-pp10).dot(ng10); Oi = Ii-dv10*PLATE_W
            for a in (0.0, 0.5*(PLATE_W-sw), PLATE_W-sw, PLATE_W-0.5*sw, PLATE_W):
                c_ = Oi+dv10*a; V += [c_+ng10*OFF_F, c_+ng10*OFF_B]
        def pv(k, a, side): return base+k*10+a*2+side
        for k in range(NP):
            for a in range(4):
                F.append((pv(k, a, 0), pv(k+1, a, 0), pv(k+1, a+1, 0), pv(k, a+1, 0))); M.append(MATF if a < 2 else BLK)
                F.append((pv(k, a+1, 1), pv(k+1, a+1, 1), pv(k+1, a, 1), pv(k, a, 1))); M.append(BLK)
            F.append((pv(k, 0, 1), pv(k+1, 0, 1), pv(k+1, 0, 0), pv(k, 0, 0))); M.append(BLK)
            F.append((pv(k, 4, 0), pv(k+1, 4, 0), pv(k+1, 4, 1), pv(k, 4, 1))); M.append(BLK)
        for k, rev_ in ((0, True), (NP, False)):
            for a in range(4):
                f = (pv(k, a, 0), pv(k, a+1, 0), pv(k, a+1, 1), pv(k, a, 1)); F.append(tuple(reversed(f)) if rev_ else f); M.append(BLK)
        me = bpy.data.meshes.new('CKPT_PostFlange_'+s); me.from_pydata([tuple(v) for v in V], [], F)
        names = []
        for m in M:
            if m not in names: names.append(m)
        for m in names: me.materials.append(bpy.data.materials[m])
        for p, m in zip(me.polygons, M): p.material_index = names.index(m); p.use_smooth = True
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for e in bm.edges:
            if len(e.link_faces) == 2 and (e.calc_face_angle(0.0) > math.radians(40) or e.link_faces[0].material_index != e.link_faces[1].material_index): e.smooth = False
        nm = sum(1 for e in bm.edges if not e.is_manifold); bm.to_mesh(me); bm.free()
        # cabin face must point to the cabin
        fc = [p for p in me.polygons if me.materials[p.material_index].name == MATF]
        if fc and fc[len(fc)//2].normal.dot(CAB-fc[len(fc)//2].center) < 0:
            for p in me.polygons: p.flip()
            me.update()
        ob = bpy.data.objects.new('CKPT_PostFlange_'+s, me)
        for c in rev.users_collection: c.objects.link(ob)
        for k_ in rev.keys():
            if k_ != 'detail' and not k_.startswith('_'): ob[k_] = rev[k_]
        ob['detail'] = ("A-post lining flange %s (2026-10-16, UHQ photo both sides): the post lining covers the windshield margin from inside - "
                        "%.0f mm at WL %.3f to %.0f mm at WL %.3f, square corner at the foot (inner edge straight down to the bottom edge; %.0f/%.0f), "
                        "tapered to 0 at the top corner; inner %.0f mm black = the glazing seal at the new glass edge; glass side black (frit)"
                        % ('LH' if sg > 0 else 'RH', WA, ZA, WB, ZB, 0, 0, SEAL_W))
        # old seal faces along the widened part (they stand on the jamb at the old glass edge)
        se = bpy.data.objects['CKPT_Seal_Windshield_'+s]; SM = se.matrix_world; bm = bmesh.new(); bm.from_mesh(se.data)
        kill_f = []
        for f in bm.faces:
            c = SM @ f.calc_center_median(); best = None
            for (sL, p), w_ in zip(pts, WS):
                d = (c-p).length
                if best is None or d < best[0]: best = (d, sL, p, w_)
            if best[0] < 0.03 and best[3] > 0.006: kill_f.append(f)
        bmesh.ops.delete(bm, geom=kill_f, context='FACES'); bm.to_mesh(se.data); bm.free(); se.data.update()
        R[s] = dict(v=len(me.vertices), f=len(me.polygons), nonmanifold=nm, runs=len(runs), seal_faces_removed=len(kill_f),
                    plate_len_mm=round(s_end*1000), w_foot_mm=round(wpost(chain[3].z)*1000, 1), corner_samples=sum(1 for (sL, p), w_ in zip(pts, WS) if sL < L10 and w_ > 0.0015))
    bpy.context.view_layer.update()
    result = R
POSTFL = result

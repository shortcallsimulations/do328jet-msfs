# DO328JET - A-post foot cleanup v1 (2026-10-17).  REVIEW tool (as gw_v2 / gs_flat_v1): builds new parts in collection CKREV_PF
# (cleared first), hidden after the build; the model is not changed.  APPLY=True links them into INT_Cockpit (guard: CKPT_PostFoot_L
# exists).
# the author (after v0.79): 'You can start working on that' - the open items included 'the A-post lining at its foot is still a bit crumpled'.
# Survey (pilot-eye zooms + id renders + ray fans): the A-post lining (CKPT_Liner) stops 2-3 cm above the glareshield end; the gap is
# bridged by leftover n-gon patches (6-13 corners, sideways normals) and the bottom of the side-window reveal strip - the light shards /
# fins either side of the post foot - and the squared end of the black glareshield rail shows under the post.
# Change: a clean skirt CKPT_PostFoot_<s> (light lining colour, M_CkLiner) that continues the post lining's cockpit-facing surface
# straight down (along the post's own lean, measured from the lining 3 cm apart) from ZTOP to the glareshield end / rail, with a concave
# FLARE mm fillet onto it (UHQ photo: the lining runs down into the end piece with a smooth radius).  It sits 1 mm in front of the lining,
# so it hides the patches, the reveal fin and the rail end.  The post outline is found by a horizontal ray fan from the cockpit side
# (first hit on the lining / reveals; it stops where the fan reaches the window jamb).
# exec() with optional APPLY.
import bpy, bmesh, math
from mathutils import Vector
PFX = 'SW1_'; APPLY = globals().get('APPLY', False)
ZTOP, ZLEAN = 2.900, 0.030            # top of the skirt; second fan height above it for the lean
FLARE, NFL = 0.014, 6                 # concave fillet radius / segments at the floor
OFF = 0.001                           # in front of the lining
POST = ('CKPT_Liner', 'CKPT_Reveal_SideWin_', 'CKPT_Reveal_Windshield_', 'CKPT_PostFlange_', 'CKPT_Seal_SideWin_')
SKIP = ('GLASS', 'CUT', 'REF_', 'BAKE_', 'BP_', 'FUS_Wiper', 'LIVE_', 'CKPT_Seat', 'CKPT_Harness', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_EFB',
        'CKPT_CrewSeat', 'CKPT_HandMic', 'CKPT_MicHolder', 'SW1_')
sc = bpy.context.scene
coll = bpy.data.collections.get('CKREV_PF') or bpy.data.collections.new('CKREV_PF')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
for o in list(coll.objects):
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: bpy.data.meshes.remove(me)
RV = {'made': [], 'notes': []}
if APPLY and 'CKPT_PostFoot_L' in bpy.data.objects: raise RuntimeError('post foot already applied')

hide = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(SKIP) or o.name == 'INT_EnvOccluder')]
state = [(o, o.hide_viewport) for o in hide]
def is_post(n): return n.startswith(POST)
try:
    for o in hide: o.hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    def cast(o, d, dist=1.0):
        h, loc, nrm, idx, ob, mx = sc.ray_cast(dg, o, d, distance=dist)
        return (loc, nrm, ob.name) if h else None
    from mathutils.bvhtree import BVHTree
    def bvh(names):
        # floor = upward-facing faces (normal z > 0.35) below ZTOP of the glareshield, end pieces and lining (the post sits on the
        # lining's own sill aft of the glareshield end)
        Vs = []; Fs = []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None: continue
            ev = o.evaluated_get(dg); m = ev.to_mesh(); M = o.matrix_world; N3 = M.to_3x3(); b0 = len(Vs)
            Vs += [M @ v.co for v in m.vertices]
            for pp in m.polygons:
                nz = (N3 @ pp.normal).normalized().z; cz = (M @ pp.center).z
                if nz > 0.35 and cz < ZTOP - 0.004: Fs.append([b0 + i for i in pp.vertices])
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(Vs, Fs)
    FLOOR = bvh(['CKPT_Glareshield', 'CKPT_GSEnd_L', 'CKPT_GSEnd_R', 'CKPT_Liner'])
    KEEP = ('CKPT_Liner', 'CKPT_Reveal_Windshield_', 'CKPT_Reveal_SideWin_')
    def fan(sg, z):
        O = Vector((sg * 0.62, 3.75, z)); aim = Vector((sg * 0.80, 3.50, z))
        b = (aim - O).normalized(); out = []
        for i in range(-60, 61):
            a = math.radians(i * 0.5) * sg
            d = Vector((b.x * math.cos(a) - b.y * math.sin(a), b.x * math.sin(a) + b.y * math.cos(a), 0)).normalized()
            h = cast(O, d, 0.6)
            out.append(h[0] if (h and h[2].startswith(KEEP)) else None)
        return out, O
    for S, sg in (('L', 1.0), ('R', -1.0)):
        (f1, O), (f2, _) = fan(sg, ZTOP), fan(sg, ZTOP + ZLEAN)
        idx = [k for k, h in enumerate(f1) if h is not None]
        if len(idx) < 3: RV['notes'].append('%s: post outline not found' % S); continue
        # the longest run of post hits with gaps of <= 3 samples (the jamb shows through a sliver between lining and side reveal)
        runs = [[idx[0]]]
        for k in idx[1:]:
            if k - runs[-1][-1] <= 4: runs[-1].append(k)
            else: runs.append([k])
        run = max(runs, key=len)
        def interp(f, k):
            if f[k] is not None: return f[k]
            lo = max(j for j in run if j < k and f[j] is not None); hi = min(j for j in run if j > k and f[j] is not None)
            return f[lo].lerp(f[hi], (k - lo) / (hi - lo))
        cols = []; nskip = 0
        for k in range(run[0], run[-1] + 1):
            T1 = interp(f1, k)
            try: T2 = interp(f2, k)
            except ValueError: T2 = None
            lean = (T2 - T1) / ZLEAN if T2 is not None else None
            if lean is None or lean.length > 3.0: lean = Vector((-0.5 * sg, 0.6, 1.0))   # post lean fallback (measured ~ -0.5 / +0.6 per m)
            down = Vector((-lean.x, -lean.y, -1.0)).normalized()
            nh = Vector(((O - T1).x, (O - T1).y, 0)).normalized()
            top = T1 + nh * OFF
            loc, nrm, fi, dist = FLOOR.ray_cast(top, down, 0.15)
            if loc is None or loc.z > ZTOP - 0.006: nskip += 1; continue
            cols.append((k, top, loc, nh, down))
        RV['notes'].append('%s: fan run %d samples (%d..%d), %d columns, %d without floor' % (S, len(run), run[0], run[-1], len(cols), nskip))
        if len(cols) < 3: continue
        # profile per column: top -> straight down the post to FLARE above the floor -> concave quarter round out onto the floor
        prof_cols = []
        for (i, top, fl, nh, down) in cols:
            H = (top - fl).length
            r = min(FLARE, H * 0.45)
            pts = [top]
            start = fl - down * r                                     # FLARE above the floor on the post line
            pts.append(start)
            ctr = start + nh * r                                      # fillet centre
            for k in range(1, NFL + 1):
                a = math.pi / 2 * k / NFL
                pts.append(ctr - nh * (r * math.cos(a)) + down * (r * math.sin(a)))
            pts.append(pts[-1] + nh * 0.003)                          # small lip on the floor
            pts[-1].z -= 0.0015; pts[-2].z += 0.0005
            prof_cols.append(pts)
        nm = PFX + 'CKPT_PostFoot_' + S
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
        me = bpy.data.meshes.new(nm); NP = len(prof_cols[0]); V = [p for c in prof_cols for p in c]; F = []
        for j in range(len(prof_cols) - 1):
            for k in range(NP - 1):
                F.append([j * NP + k, j * NP + k + 1, (j + 1) * NP + k + 1, (j + 1) * NP + k])
        me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(bpy.data.materials.get('M_CkLiner')); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        # faces must face the cockpit (toward the fan origin)
        Oc = Vector((sg * 0.62, 3.75, 2.88))
        for f in bm.faces:
            if f.normal.dot(Oc - f.calc_center_median()) < 0: f.normal_flip()
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        me.update()
        ob = bpy.data.objects.new(nm, me); coll.objects.link(ob)
        ob['review_of'] = 'CKPT_PostFoot_' + S; ob['target_coll'] = 'INT_Cockpit'
        ob['detail'] = ('A-post foot %s (pf_foot_v1, 2026-10-17): the post lining continued straight down along its own lean from WL %.3f to the '
                        'glareshield end / rail with a %d mm concave fillet; hides the leftover patch faces, the side-window reveal fin and the '
                        'rail end' % (S, ZTOP, FLARE * 1000))
        RV['made'].append(nm)
        RV['notes'].append('%s: %d columns, floor z %.3f..%.3f, skirt height %.0f..%.0f mm' % (nm, len(cols), min(c[2].z for c in cols),
                           max(c[2].z for c in cols), min((c[1] - c[2]).length for c in cols) * 1000, max((c[1] - c[2]).length for c in cols) * 1000))
finally:
    for o, h in state: o.hide_viewport = h

if APPLY:
    for n in RV['made']:
        c = bpy.data.objects[n]; tgt = c['review_of']
        for cl in list(c.users_collection): cl.objects.unlink(c)
        bpy.data.collections[c.get('target_coll', 'INT_Cockpit')].objects.link(c)
        c.name = tgt; c.data.name = tgt; del c['review_of']; del c['target_coll']; c.hide_render = False; c.hide_viewport = False
    if not coll.objects: bpy.data.collections.remove(coll)
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV

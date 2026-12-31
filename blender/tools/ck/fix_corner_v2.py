# DO328JET - cockpit outboard-corner clean-up v2 (2026-10-16, the author: "Go ahead and build with those corrections and we'll see if we need
# to adjust from there").  Applies IN THE SESSION ONLY (the saved .blend is untouched - File > Revert undoes all of it):
#   1. CKPT_GSEar_<s> <- corner_v2.py build (soffit runs up to the bead's underside, photo lip on it, navy below the lip inboard)
#   2. CKPT_Glareshield: the light lip block under the bead (profile points 0-2 of every ring outboard of the tongue) collapsed onto the
#      bead's lower-aft quadrant - no slab step, the soffit meets the black piping
#   3. CKPT_Liner re-pressed behind the new soffit (_shelf70.py with the same V76 overrides; idempotent via 'pre70')
#   4. CKPT_Reveal_Windshield_<s>: the twisted faces at the post foot (centre |BL| > 0.70, WL < 2.92, STA > 3.35) removed
#   5. AIRFLOW unit on CKPT_WingLower_<s> moved AIRFLOW_DX outboard (UHQ / blue front / LH close-up: ~8-12 cm), kept on the face
# exec() with optional STEPS (subset of 1-5).  Result in FIXC.
import bpy, bmesh, math, json, time
from mathutils import Vector
B = r"C:\dev\do328jet\blender"; T0 = time.time()
STEPS = set(globals().get('STEPS', [1, 2, 3, 4, 5])); AIRFLOW_DX = globals().get('AIRFLOW_DX', 0.100)
R_ = 0.0065                                                                   # V7 bead_r
LIP2 = [(-0.0005, -R_-0.0012), (0.5*R_, -0.866*R_-0.0008), (0.75*R_, -0.66*R_-0.0004)]
OVR = {'k_dy': 0.0, 'k_dz': 0.0, 'lip': LIP2}
R = {}
def wset(o, i, p):
    o.data.vertices[i].co = o.matrix_world.inverted() @ p
# ---- 1. shelves
if 1 in STEPS:
    g = {'__name__': '__corner__', 'V76_OVR': {'k_dy': 0.0, 'k_dz': 0.0}}
    exec(open(B+r"\tools\ck\corner_v2.py", encoding='utf-8').read(), g); R['corner'] = {k: g['result'].get(k) for k in ('UW', 'L', 'R', 'dist_to_old_shelf_mm')}
    for s in ('L', 'R'):
        src = bpy.data.objects['CKR_GSEar_'+s]; dst = bpy.data.objects['CKPT_GSEar_'+s]
        me = src.data.copy(); me.transform(dst.matrix_world.inverted() @ src.matrix_world); old = dst.data; dst.data = me; me.name = old.name+'_v2'
        dst['detail'] = src.get('detail', '')+"; v2: soffit to the bead underside"
        bpy.data.objects.remove(src, do_unlink=True)
        if old.users == 0: bpy.data.meshes.remove(old)
    c = bpy.data.collections.get('CKREV_Corner')
    if c and not c.objects: bpy.data.collections.remove(c)
# ---- 2. glareshield lip block -> onto the bead
if 2 in STEPS:
    o = bpy.data.objects['CKPT_Glareshield']; me = o.data; M = o.matrix_world; NR = 11
    mats = [m.name for m in me.materials]; nv = len(me.vertices); ok = nv % NR == 0; rings = set(); bad = 0
    if ok:
        for p in me.polygons:
            if mats[p.material_index] == 'M_CkLiner':
                ks = {vi % NR for vi in p.vertices}
                if not ks <= {0, 1, 2, 3}: bad += 1
                rings |= {vi//NR for vi in p.vertices}
    moved = 0; rerr = []
    if ok and bad == 0:
        for ri in sorted(rings):
            b = ri*NR; p3 = M @ me.vertices[b+3].co; p4 = M @ me.vertices[b+4].co          # bead -30 deg / 0 deg
            cy, cz = p4.y-R_, p4.z; rerr.append(abs(math.hypot(p3.y-cy, p3.z-cz)-R_))
            for k, (dy, dz) in enumerate(LIP2):
                q = M @ me.vertices[b+k].co; wset(o, b+k, Vector((q.x, cy+dy, cz+dz))); moved += 1
        me.update()
    R['glare'] = dict(ok=ok and bad == 0, rings=len(rings), moved=moved, bead_fit_err_mm=round(max(rerr)*1000, 2) if rerr else None)
# ---- 3. liner press behind the new soffit
if 3 in STEPS:
    s70 = open(B+r"\_shelf70.py", encoding='utf-8').read()
    key = "V76 = GL['v76']; CLR = V76.get('liner_clr', 0.004)"
    assert key in s70
    s70 = s70.replace(key, "V76 = GL['v76']; V76.update(globals().get('V76_OVR', {})); CLR = V76.get('liner_clr', 0.004)")
    g = {'__name__': '__s70__', 'V76_OVR': OVR}; exec(s70, g); R['liner'] = {k: g['SHELF70'].get(k) for k in ('pre70', 'shelf', 'cap', 'border', 'ext', 'free', 'skin_clamped', 'dz_max_mm', 'dz_min_mm', 'sec')}
# ---- 4. reveal spikes at the post foot
if 4 in STEPS:
    R['reveal'] = {}
    for s, sg in (('L', 1.0), ('R', -1.0)):
        o = bpy.data.objects['CKPT_Reveal_Windshield_'+s]; M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if (lambda c: sg*c.x > 0.70 and c.z < 2.92 and c.y > 3.35)(M @ f.calc_center_median())]
        R['reveal'][s] = len(kill)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
# ---- 5. AIRFLOW unit outboard on the face under the wing
if 5 in STEPS:
    from mathutils.bvhtree import BVHTree
    AF = {'M_MP_Label', 'M_MP_LabelW', 'M_MP_Chrome', 'M_CkPlacard', 'M_PL_TxtW', 'M_GP_Slot'}
    R['airflow'] = {}
    for s, sg in (('L', 1.0), ('R', -1.0)):
        o = bpy.data.objects['CKPT_WingLower_'+s]; me = o.data; M = o.matrix_world; mats = [m.name for m in me.materials]
        face = [p for p in me.polygons if mats[p.material_index] == 'M_CkPanel']
        T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in face])
        def fy(x, z):
            h = T.ray_cast(Vector((x, 3.40, z)), Vector((0, -1, 0)), 0.5); return h[0].y if h[0] is not None else None
        sel = set()
        for p in me.polygons:
            if mats[p.material_index] in AF:
                c = M @ p.center
                if 0.688 <= sg*c.x <= 0.726: sel |= set(p.vertices)
        dyv = []
        for vi in sel:
            w = M @ me.vertices[vi].co; y0 = fy(w.x, w.z); y1 = fy(w.x+sg*AIRFLOW_DX, w.z)
            dy = (y1-y0) if (y0 is not None and y1 is not None) else 0.0; dyv.append(dy)
            wset(o, vi, Vector((w.x+sg*AIRFLOW_DX, w.y+dy, w.z)))
        me.update(); R['airflow'][s] = dict(verts=len(sel), dy_mm=[round(min(dyv)*1000, 2), round(max(dyv)*1000, 2)] if dyv else None)
bpy.context.view_layer.update()
R['t'] = round(time.time()-T0, 1)
FIXC = R

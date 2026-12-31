# DO328JET v0.61 (2026-10-13) - window reveals end short of the glass (the author's v0.60 test: "at a certain zoom the windows change geometry").
# The interior reveal bands CKPT_Reveal_<Windshield|SideWin>_<s> (build_cockpit: lining -> the outline ON the outer skin) run through the
# exterior glass GLASS_Cockpit and end exactly on the skin FUS_Body (28 / 40 vertices at 0 mm, 1.3-1.4 mm from the window retainers):
# interior and exterior geometry crossing / touching within a millimetre, so which one wins the depth test can flip with the view (zoom)
# and the window outline seen from the seat changes.  Each band is a two-ring loft (outer ring a_i on the skin, inner ring b_i at the
# lining); every outer vertex is pulled back along its b -> a line to GAP in front of the first glass / skin / retainer surface met from
# the cabin side.  The rubber seals (build_glare) still close the glass edge.  Geometry-idempotent (a trimmed band meets nothing within
# GAP), so it runs in every chain pass after liner_earcut (which restores its own source meshes on undo).
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GAP = float(globals().get('REVEAL_GAP', 0.004))
dg = bpy.context.evaluated_depsgraph_get()
def tree(names):
    V = []; F = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); k = len(V)
        V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i+k for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
EXT = tree(['GLASS_Cockpit', 'FUS_Body', 'FUS_WinRetainer_L', 'FUS_WinRetainer_R'])
R = {}
for base in ('Windshield', 'SideWin'):
    for s in 'LR':
        n = 'CKPT_Reveal_%s_%s' % (base, s); o = bpy.data.objects.get(n)
        if o is None: R[n] = 'missing'; continue
        me = o.data; M = o.matrix_world; Mi = M.inverted(); nv = len(me.vertices)
        if nv % 2: R[n] = 'odd vertex count %d - skipped' % nv; continue
        h = nv//2; moved = 0; mx = 0.0; nohit = 0
        for i in range(h):
            a = M @ me.vertices[i].co; b = M @ me.vertices[h+i].co
            # outer ring = the one further from the cabin axis (build_cockpit lofts outline-on-skin -> lining)
            ra = (a-Vector((0.0, a.y, 2.60))).length; rb = (b-Vector((0.0, b.y, 2.60))).length
            ia, ib = (i, h+i) if ra >= rb else (h+i, i)
            pa = M @ me.vertices[ia].co; pb = M @ me.vertices[ib].co; d = pa-pb; L = d.length
            if L < 1e-6: continue
            d /= L
            hit = EXT.ray_cast(pb, d, L+0.01)
            if hit[0] is None: nohit += 1; continue
            Lh = (hit[0]-pb).length
            if Lh-GAP < L-1e-5:
                if Lh-GAP < 0.5*L: R.setdefault('short', []).append([n, i, round(Lh*1000, 1), round(L*1000, 1)]); continue
                new = pb+d*(Lh-GAP); mx = max(mx, (pa-new).length)
                me.vertices[ia].co = Mi @ new; moved += 1
        me.update()
        R[n] = {'pairs': h, 'trimmed': moved, 'max_trim_mm': round(mx*1000, 1), 'no_hit': nohit}
REVEAL61 = R
result = R

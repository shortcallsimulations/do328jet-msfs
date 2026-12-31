# DO328JET v0.70 (2026-10-14) - airframe lining CKPT_Liner pressed behind the glareshield-end shelves (glare_v76.py / gs76.py).
# The shelf (CKPT_GSEar_<s>) is seen from below (it faces aft-down, the pilot looks up at it); the generic lining crossed it and stood in
# front of the panel wing (shards, the wing clipped to a small triangle).  Every lining vertex
#   * over the shelf footprint (aft of the face plane, between the trim diagonal and the outboard edge) -> shelf WL + LINER_CLR (above it,
#     towards the skin; the shelf itself keeps skin_clr under the skin's inner surface, so the lining stays inside the skin);
#   * over the wing / shoulder top edge forward of the cap (up to 50 mm forward of the face plane) -> riser top + LINER_CLR;
#   * the window-foot border round / aft of the bead outboard of the tongue -> into the light lip block under the bead (STA and WL);
#   * far away (|BL| < 0.45 or > 0.98, WL < 2.42, outside STA 2.95-3.62, above the windshield foot / side-window sill) -> unchanged;
#   * everything in between: harmonic (Laplace) relaxation of the WL shift over the mesh edges (smooth fall-off, no folds).
# Idempotent: the original positions are kept in the point attribute 'pre70' (written on the first run) and restored before each press.
# MODE = 'apply' (default) | 'undo' (restore the originals and stop).  Result -> SHELF70 (dict) and review\gs_end_v070\_shelf70.json.
import bpy, json, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"; MODE = globals().get('MODE', 'apply')
MPG = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MPG)
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
GL = MPG['GLARE']; V7 = GL['v7']; V76 = GL['v76']; CLR = V76.get('liner_clr', 0.004)
T0 = time.time(); R = {'mode': MODE}
ob = bpy.data.objects['CKPT_Liner']; me = ob.data; M = ob.matrix_world; Mi = M.inverted()
at = me.attributes.get('pre70')
if at is None:
    at = me.attributes.new('pre70', 'FLOAT_VECTOR', 'POINT')
    for i, v in enumerate(me.vertices): at.data[i].vector = v.co
    R['pre70'] = 'stored'
else:
    for i, v in enumerate(me.vertices): v.co = at.data[i].vector
    R['pre70'] = 'restored'
if MODE == 'undo':
    me.update(); SHELF70 = R
else:
    dg = bpy.context.evaluated_depsgraph_get()
    so = bpy.data.objects['FUS_Body']; se = so.evaluated_get(dg); sm = se.to_mesh(); SM = so.matrix_world
    SKB = BVHTree.FromPolygons([SM @ v.co for v in sm.vertices], [tuple(p.vertices) for p in sm.polygons]); se.to_mesh_clear()
    def skin_in(x, y):
        h = SKB.ray_cast(Vector((x, y, 2.40)), Vector((0.0, 0.0, 1.0)), 1.0)
        return h[0].z if h[0] is not None else None
    N = {'G76': dict(GLARE=GL, V7=V7, V76=V76, WING=MPG['WING'], SHOULDER=MPG['PANEL_SHOULDER'], P0=tuple(KG['PANEL_P0']),
                     TILT=KG['PANEL_TILT'], skin=skin_in)}
    exec(open(SCR+r"\gs76.py", encoding="utf-8").read(), N); V76L = GL['v76']['lip']
    P0w = N['pp'](0.0, 0.0, 0.0); PN = N['_PN']; cu = MPG['PANEL_SHOULDER'][-1][0]
    W = [M @ v.co for v in me.vertices]
    def dface(p): return (p.y-P0w[1])*PN[1]+(p.z-P0w[2])*PN[2]
    EXT = float(globals().get('EXT', 0.05)); ext = {}
    cls = {}; dz = {}; dyb = {}; cnt = {'fix0': 0, 'shelf': 0, 'cap': 0, 'border': 0, 'free': 0}; nclamp = 0
    for i, p in enumerate(W):
        u = abs(p.x)
        if not (0.40 <= u <= 1.0 and 2.38 <= p.z <= 2.97 and 2.92 <= p.y <= 3.65): continue
        g = N['glass'](min(u, 0.834))
        if u < 0.45 or u > 0.98 or p.z < 2.42 or p.y > 3.62 or p.y < 2.95 or (u <= 0.834 and p.z > g[1]+0.006) or (u > 0.834 and p.z > 2.78):
            cls[i] = 'fix0'; dz[i] = 0.0; cnt['fix0'] += 1; continue
        sg = 1.0 if p.x >= 0 else -1.0
        zs, t = N['shelf_z_at'](u, p.y, sg) if dface(p) > -0.0005 else (None, None)
        if zs is not None:
            cls[i] = 'shelf'; dz[i] = zs+CLR-p.z; cnt['shelf'] += 1; continue
        if N['UT']+0.003 <= u <= N['UE']+0.015:                  # window-foot border round / aft of the bead: into the lip block
            cy, cz = N['bead_c'](min(u, N['UE'])); K = N['top_line'](min(u, N['UE']))
            if K[0]-0.006 <= p.y <= cy+0.07 and K[1]-0.020 <= p.z <= cz+0.005:     # v0.70b: down to 20 mm under the lip (teeth)
                cls[i] = 'border'; dz[i] = min(max(p.z, cz+V76L[0][1]+0.003), cz+V76L[2][1]-0.002)-p.z; dyb[i] = min(p.y, cy+V76L[1][0]-0.002)-p.y; cnt['border'] += 1; continue
        f = N['foot_c'](u, sg); Rw = N['rows'](u, sg)
        if N['u_in'](0.0) <= u <= N['u_out'](0.0) and f[0]-0.05 <= p.y < Rw[0][1] and p.z > f[1]-0.02:
            cls[i] = 'cap'; dz[i] = Rw[1][2]+CLR-p.z; cnt['cap'] += 1; continue
        if dface(p) > 0.0005:                                    # v0.70b: just outboard of the shelf's outer edge the lining follows
            t = N['shelf_t_at_y'](u, p.y)                        # the shelf's plane, fading out over EXT (no shading break at the edge)
            if 0.0 <= t <= 1.0 and N['u_out'](t) < u <= N['u_out'](t)+EXT:
                w = 1.0-N['sstep'](N['u_out'](t), N['u_out'](t)+EXT, u)
                cls[i] = 'ext'; ext[i] = (w, N['shelf_c'](u, t, sg)[1]+CLR-p.z); dz[i] = 0.0; cnt['ext'] = cnt.get('ext', 0)+1; continue
        cls[i] = 'free'; dz[i] = 0.0; cnt['free'] += 1
    adj = {i: set() for i in cls}
    for e in me.edges:
        a, b = e.vertices
        if a in adj: adj[a].add(b)
        if b in adj: adj[b].add(a)
    def relax(free):
        it = 0
        for it in range(6000):
            mx = 0.0
            for i in free:
                nb = adj[i]; s_ = 0.0; n_ = 0
                for j in nb:
                    s_ += dz.get(j, 0.0); n_ += 1                # neighbours outside the box count as fixed (0)
                if n_ == 0: continue
                a_ = s_/n_; d_ = abs(a_-dz[i])
                if d_ > mx: mx = d_
                dz[i] = a_
            if mx < 2e-7: break
        return it
    it = relax([i for i in cls if cls[i] in ('free', 'ext')])          # pass 1: harmonic fall-off everywhere
    for i, (w, d_) in ext.items(): dz[i] = w*d_+(1.0-w)*dz[i]          # pass 2: blend the edge zone onto the shelf's plane, fix it, relax
    it += relax([i for i in cls if cls[i] == 'free'])
    for i, d_ in dz.items():
        if d_ != 0.0 or i in dyb:
            p = W[i]; zn = p.z+d_; yn = p.y+dyb.get(i, 0.0)
            if cls[i] != 'border':
                sk = skin_in(p.x, yn)                                   # never outside the skin (the relaxed fall-off too)
                if sk is not None and zn > sk-0.004 and zn > p.z: zn = max(p.z, sk-0.004); nclamp += 1
            me.vertices[i].co = Mi @ Vector((p.x, yn, zn))
    me.update()
    vals = [d_ for d_ in dz.values()]
    R.update(cnt); R['skin_clamped'] = nclamp; R['iters'] = it; R['dz_max_mm'] = round(max(vals)*1000, 1); R['dz_min_mm'] = round(min(vals)*1000, 1)
    R['wing_corner_u'] = round(N['UW'], 4); R['sec'] = round(time.time()-T0, 1)
    SHELF70 = R
json.dump(R, open(SCR+r"\review\gs_end_v070\_shelf70.json", 'w'), default=str)
result = R

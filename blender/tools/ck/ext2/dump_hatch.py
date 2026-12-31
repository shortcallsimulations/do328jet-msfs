# hatch dump for clean_hatch_tex.py (frame 0, world): per hatch door outer tris (UV_TEX + xyz), outer-region boundary points (2 mm),
# FUS_BellyQuad tris within 160 mm of the boundary.  Same keys as hatch_dump_wide.npz.
import bpy, bmesh, sys, numpy as np
from mathutils import Vector, kdtree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
bpy.context.scene.frame_set(0)
HATCH = ['DOOR_HydA_L', 'DOOR_HydB_R', 'DOOR_O2Bottle_R', 'DOOR_O2Service_R', 'DOOR_LPAir_R', 'PANEL_BrakeBay']
def tris(o, sel):
    me = o.data; me.calc_loop_triangles(); uv = me.uv_layers['UV_TEX']; mw = o.matrix_world
    co = np.array([(mw @ v.co)[:] for v in me.vertices]); U = np.zeros((len(me.loops), 2)); uv.data.foreach_get('uv', U.ravel())
    L = np.zeros((len(me.loop_triangles), 3), np.int64); me.loop_triangles.foreach_get('loops', L.ravel())
    V = np.zeros((len(me.loop_triangles), 3), np.int64); me.loop_triangles.foreach_get('vertices', V.ravel())
    P = np.zeros(len(me.loop_triangles), np.int64); me.loop_triangles.foreach_get('polygon_index', P)
    m = sel(P, V, co)
    return U[L[m]], co[V[m]]
out = {}
sk = bpy.data.objects['FUS_BellyQuad']
for hn in HATCH:
    o = bpy.data.objects[hn]; me = o.data; mw = o.matrix_world; n3 = mw.to_3x3()
    mats = [s.material.name if s.material else None for s in o.material_slots]; bi = mats.index('M_Blockout')
    acc = Vector()
    for p in me.polygons:
        if p.material_index == bi: acc += (n3 @ p.normal) * p.area
    ax = acc.normalized()
    outer = np.array([p.material_index == bi and (n3 @ p.normal).normalized().dot(ax) >= 0.5 for p in me.polygons])
    dT, dX = tris(o, lambda P, V, co: outer[P])
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bp = []
    for e in bm.edges:
        k = sum(1 for f in e.link_faces if outer[f.index])
        if k == 1:
            a = mw @ e.verts[0].co; b = mw @ e.verts[1].co; n = max(1, int((b - a).length / 0.002))
            for i in range(n + 1): bp.append((a + (b - a) * (i / n))[:])
    bm.free(); bp = np.array(bp)
    kd = kdtree.KDTree(len(bp))
    for i, p in enumerate(bp): kd.insert(Vector(p), i)
    kd.balance()
    sco = np.array([(sk.matrix_world @ v.co)[:] for v in sk.data.vertices])
    near = np.array([kd.find(Vector(c))[2] < 0.16 for c in sco])
    sT, sX = tris(sk, lambda P, V, co: near[V].any(1))
    out[hn + '|bnd'] = bp; out[hn + '|dT'] = dT; out[hn + '|dX'] = dX; out[hn + '|sT|FUS_BellyQuad'] = sT; out[hn + '|sX|FUS_BellyQuad'] = sX
    print('HATCH', hn, len(dT), len(bp), len(sT))
np.savez_compressed(OUT, **out)

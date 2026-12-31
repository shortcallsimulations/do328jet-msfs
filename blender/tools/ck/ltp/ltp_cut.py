# ltp: find + delete the r7c scoop faces in a side panel bmesh (LH coords via side sign s), return the hole loop info.
def cut_scoop(bm, s, F):
    bm.verts.ensure_lookup_table()
    def yz(v): return (v.co.y, v.co.z)
    sv = set()
    for v in bm.verts:
        y, z = yz(v)
        if not (3.79 < y < 3.95 and 2.61 < z < 2.73): continue
        d = s * v.co.x - F.FX(y, z); dp = dpoly((y, z), SCOOP)
        if ((inpoly((y, z), SCOOP) or dp < 0.0003) and d > -0.0008) or (d > 0.0003 and dp < 0.006): sv.add(v)
    dele = [f for f in bm.faces if all(v in sv for v in f.verts)]
    bmesh.ops.delete(bm, geom=dele, context='FACES')
    loose = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    # boundary loop around the region
    be = [e for e in bm.edges if len(e.link_faces) == 1 and all(3.78 < v.co.y < 3.96 and 2.60 < v.co.z < 2.73 for v in e.verts)
          and any(dpoly(yz(v), SCOOP) < 0.0004 for v in e.verts)]
    return dele, sv, be
def loop_from(bm, start_edges, region):
    """walk boundary edges (1 linked face) from start_edges' first vertex, staying inside region(v); returns ordered vertex list"""
    adj = {}
    for e in bm.edges:
        if len(e.link_faces) != 1 or not all(region(v) for v in e.verts): continue
        a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    v0 = start_edges[0].verts[0]; loop = [v0]; prev = None; cur = v0
    for _ in range(5000):
        nx = [w for w in adj.get(cur, []) if w is not prev]
        if not nx: break
        prev, cur = cur, nx[0]
        if cur is v0: break
        loop.append(cur)
    closed = cur is v0
    return loop, closed, adj

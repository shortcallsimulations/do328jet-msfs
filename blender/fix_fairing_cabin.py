# DO328JET - keep the belly / wing-root fairing out of the cabin (2026-10-07).
# Found in the exit-row check: FUS_BellyFairing's inner surface stood up to 0.17 m above the cabin carpet from STA ~9.5 to 13.5
# (WL 1.81 at BL 0.5, 1.93 at the wall) - in the sim the exterior model is drawn in the cabin view too.  Fix: a Boolean DIFFERENCE
# at the end of FUS_BellyFairing's stack with CUT_FairingInterior = the fuselage interior (FUS_Body sections inset 15 mm) above
# WL 1.70, STA 8.0-15.0.  Everything removed lies inside the fuselage skin, so nothing changes from outside.
# v1.1 (2026-10-10, cabin photo review): a second strip stood through the carpet at STA 7.70-7.95 (WL 1.79 in the aisle, 1.95 at the
# walls - seen as a 'plate' across the aisle in the photo-match renders) -> the cutter now starts at STA 7.3.
import bpy, bmesh, math
from mathutils import Vector
scn = bpy.context.scene; vl = bpy.context.view_layer
INSET, ZMIN, Y0, Y1, NS, NA = 0.015, 1.70, 7.3, 15.0, 38, 64
FBM = bpy.data.objects['FUS_Body'].data
def section(y):
    bm = bmesh.new(); bm.from_mesh(FBM)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    P = P+[Vector((-p.x, p.y, p.z)) for p in P]
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    A = sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P)
    A = [(a-2*math.pi, r_) for a, r_ in A[-3:]]+A+[(a+2*math.pi, r_) for a, r_ in A[:3]]
    xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
    def rf(phi):
        for i in range(1, len(xs)):
            if phi <= xs[i]:
                t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
        return rs[-1]
    return zc, rf
rings = []
for k in range(NS+1):
    y = Y0+(Y1-Y0)*k/NS; zc, rf = section(y); ring = []
    for j in range(NA):
        ph = -math.pi+2*math.pi*j/NA; r = rf(ph)-INSET
        x, z = r*math.sin(ph), zc+r*math.cos(ph)
        if z < ZMIN:                                   # clip to the floor plane: slide along the ray to z = ZMIN
            z = ZMIN; x = math.copysign(min(abs(x), abs((ZMIN-zc)*math.tan(ph)) if abs(math.cos(ph)) > 1e-6 else abs(x)), x)
        ring.append((x, y, z))
    rings.append(ring)
V = [v for r in rings for v in r]; F = []
for k in range(NS):
    for j in range(NA):
        a = k*NA+j; b = k*NA+(j+1) % NA; F.append((a, b, b+NA, a+NA))
F.append(tuple(reversed(range(NA)))); F.append(tuple(range(NS*NA, (NS+1)*NA)))
old = bpy.data.objects.get("CUT_FairingInterior")
if old:
    m0 = old.data; bpy.data.objects.remove(old, do_unlink=True)
    if m0 and m0.users == 0: bpy.data.meshes.remove(m0)
me = bpy.data.meshes.new("CUT_FairingInterior"); me.from_pydata(V, [], F); me.update()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
C = bpy.data.collections.get("CUT_Body") or scn.collection
cut = bpy.data.objects.new("CUT_FairingInterior", me); C.objects.link(cut); cut.display_type = 'WIRE'; cut.hide_render = True
cut["detail"] = "Fuselage interior above WL %.2f (FUS_Body sections inset %.3f), STA %.1f-%.1f - keeps FUS_BellyFairing out of the cabin" % (ZMIN, INSET, Y0, Y1)
fb = bpy.data.objects["FUS_BellyFairing"]
for m in [m for m in fb.modifiers if m.name == "CabinClear"]: fb.modifiers.remove(m)
md = fb.modifiers.new("CabinClear", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
vl.update()
dg = bpy.context.evaluated_depsgraph_get(); out = {}
for y in (7.75, 7.9, 9.5, 10.0, 11.0, 12.0, 12.5, 13.5):
    row = []
    for x in (0.5, 0.8, 0.95, -0.95):
        r = scn.ray_cast(dg, Vector((x, y, 2.6)), Vector((0, 0, -1)), distance=1.2)
        row.append((r[4].name[:12] if r[0] else None, round(r[1].z, 3) if r[0] else None))
    out[y] = row
fe = fb.evaluated_get(dg)
result = {"stack": [m.name for m in fb.modifiers], "polys_eval": len(fe.data.polygons), "probe": out}

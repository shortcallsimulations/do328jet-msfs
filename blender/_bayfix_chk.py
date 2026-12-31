# check the rebuilt bay doors: crease angles between neighbouring skin faces, manifold, sizes
import bpy, bmesh, math
res = {}
for name in ('DOOR_HydA_L', 'DOOR_HydB_R', 'DOOR_O2Service_R', 'DOOR_O2Bottle_R', 'DOOR_LPAir_R', 'PANEL_BrakeBay'):
    o = bpy.data.objects.get(name)
    if o is None: res[name] = 'missing'; continue
    bm = bmesh.new(); bm.from_mesh(o.data); slots = [s.material.name if s.material else '' for s in o.material_slots]
    angs = []
    for e in bm.edges:
        if len(e.link_faces) != 2: continue
        f1, f2 = e.link_faces
        if slots[f1.material_index] != slots[f2.material_index] or slots[f1.material_index] not in ('M_Blockout', 'M_DoorInner'): continue
        if f1.normal.dot(f2.normal) < 0.5: continue          # rim / wall edges
        angs.append(math.degrees(f1.normal.angle(f2.normal, 0.0)))
    angs.sort(); n = len(angs)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    tiny = sum(1 for f in bm.faces if f.calc_area() < 2e-7)
    res[name] = dict(polys=len(bm.faces), verts=len(bm.verts), p50=round(angs[n//2], 2), p90=round(angs[int(n*0.9)], 2),
                     p99=round(angs[int(n*0.99)], 2), gt5=sum(1 for a in angs if a > 5), nonmanifold=nonman, tiny_faces=tiny,
                     anim=bool(o.animation_data and o.animation_data.action) or bool(o.animation_data and o.animation_data.nla_tracks))
    bm.free()
result = res

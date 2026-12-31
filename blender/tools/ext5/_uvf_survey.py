# DO328JET - FUSELAGE texture set survey for the UV layout (read-only, background, 2026-10-21)
# per object: faces / tris / area, outer vs inner faces (normal away from the section centre (0, y, zc(y)), the occluder-tuck rule),
# sharp edges, UV layers, materials; FUS_Fuselage: fq_part / fq_tag attribute values with STA / WL ranges and areas, boundary loops of
# the outer surface (openings) with their STA / WL boxes.
#   usage: blender -b <main.blend> --python _uvf_survey.py -- <out.json>
import bpy, bmesh, json, sys, math, time
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1]; t0 = time.time()
SET = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']
fu = bpy.data.objects['FUS_Fuselage']; MF = fu.matrix_world; zb = {}
for v in fu.data.vertices:
    p = MF @ v.co; k = int(math.floor(p.y/0.05)); a = zb.setdefault(k, [9e9, -9e9]); a[0] = min(a[0], p.z); a[1] = max(a[1], p.z)
def zc(y):
    k = int(math.floor(y/0.05)); a = zb.get(k) or zb.get(k-1) or zb.get(k+1) or [2.0, 2.0]; return 0.5*(a[0]+a[1])
R = {'objects': {}}
for n in SET:
    o = bpy.data.objects.get(n)
    if o is None or o.type != 'MESH': R['objects'][n] = 'missing'; continue
    me = o.data; M = o.matrix_world; R3 = M.to_3x3()
    out_a = in_a = 0.0; nout = nin = 0; tris = 0; mats = {}
    for p in me.polygons:
        c = M @ p.center; nn = (R3 @ p.normal).normalized(); r = c - Vector((0, c.y, zc(c.y))); a = p.area   # (unscaled meshes)
        tris += len(p.vertices) - 2
        mn = me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else None
        mats[mn] = round(mats.get(mn, 0) + a, 4)
        if r.length > 1e-6 and nn.dot(r.normalized()) > 0.1: out_a += a; nout += 1
        else: in_a += a; nin += 1
    bb = [M @ Vector(c) for c in o.bound_box]
    R['objects'][n] = {'faces': len(me.polygons), 'tris': tris, 'verts': len(me.vertices), 'area_out': round(out_a, 3), 'area_in': round(in_a, 3),
                       'faces_out': nout, 'uv': [l.name for l in me.uv_layers], 'mats': mats, 'parent': o.parent.name if o.parent else None,
                       'sta': [round(min(b.y for b in bb), 3), round(max(b.y for b in bb), 3)],
                       'wl': [round(min(b.z for b in bb), 3), round(max(b.z for b in bb), 3)],
                       'bl': [round(min(b.x for b in bb), 3), round(max(b.x for b in bb), 3)],
                       'sharp': sum(1 for e in me.edges if e.use_edge_sharp), 'seams': sum(1 for e in me.edges if e.use_seam)}
# FUS_Fuselage attributes
me = fu.data; parts = {}
for an in ('fq_part', 'fq_tag'):
    at = me.attributes.get(an)
    if at is None: continue
    d = {}
    for p in me.polygons:
        k = at.data[p.index].value; c = MF @ p.center; e = d.setdefault(k, [0, 0.0, 9e9, -9e9, 9e9, -9e9])
        e[0] += 1; e[1] += p.area; e[2] = min(e[2], c.y); e[3] = max(e[3], c.y); e[4] = min(e[4], c.z); e[5] = max(e[5], c.z)
    parts[an] = {str(k): [v[0], round(v[1], 2), round(v[2], 3), round(v[3], 3), round(v[4], 3), round(v[5], 3)] for k, v in sorted(d.items())}
R['fus_attrs'] = parts
# boundary loops of the outer faces (openings)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
R3 = MF.to_3x3(); outer = set()
for f in bm.faces:
    c = MF @ f.calc_center_median(); nn = (R3 @ f.normal).normalized(); r = c - Vector((0, c.y, zc(c.y)))
    if r.length > 1e-6 and nn.dot(r.normalized()) > 0.1: outer.add(f.index)
bed = [e for e in bm.edges if sum(1 for f in e.link_faces if f.index in outer) == 1]
seen = set(); loops = []
adj = {}
for e in bed:
    for v in e.verts: adj.setdefault(v.index, []).append(e)
for e in bed:
    if e.index in seen: continue
    st = [e]; seen.add(e.index); comp = []
    while st:
        x = st.pop(); comp.append(x)
        for v in x.verts:
            for y in adj[v.index]:
                if y.index not in seen: seen.add(y.index); st.append(y)
    pts = [MF @ v.co for x in comp for v in x.verts]
    loops.append({'edges': len(comp), 'sta': [round(min(p.y for p in pts), 3), round(max(p.y for p in pts), 3)],
                  'wl': [round(min(p.z for p in pts), 3), round(max(p.z for p in pts), 3)], 'bl': [round(min(p.x for p in pts), 3), round(max(p.x for p in pts), 3)]})
bm.free()
R['outer_faces'] = len(outer); R['outer_boundary_loops'] = sorted(loops, key=lambda l: l['sta'][0])
R['sec'] = round(time.time()-t0, 1)
json.dump(R, open(OUT, 'w'), indent=1)
print('UVF survey done', R['sec'])

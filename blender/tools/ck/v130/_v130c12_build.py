# DO328JET v1.30 c12 (2026-10-26, the author: "Yes go ahead and make the changes export and deploy. If you can clean up the mesh in that area too")
# Corner junction from two-view triangulation (pano + clean photo) + cleanup, cloud generator /home/claude/do328/pano2/gsend11.py:
#  lining nose 4.5 cm aft of the panel over the slip indicator, seal re-routed and stopping at BL 0.614, chamfered navy end face with
#  liner wrap, end-slab lip matched to the centre glareshield at BL 0.47, liner web closing the see-through under the slab end,
#  lining clamped onto the A-post (no comb slits), denser lining rows (RVSM recess end without folded slivers), panel patch to WL 2.7615.
# Starts from the CURRENT main (v1.30 c11, 8083d958) and only replaces the corner objects.
#   blender -b <main copy> --factory-startup --python _v130c12_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'deleted': [], 'added': {}, 'errors': [], 'bbox': {}}
coll = D.collections['INT_Cockpit']
for n in P['delete']:
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    if o.children: R['errors'].append('has children ' + n); continue
    me = o.data if o.type == 'MESH' else None; D.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0: D.meshes.remove(me)
    R['deleted'].append(n)
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    me = D.meshes.new(j['name']); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in j['verts']]; bm.verts.ensure_lookup_table(); nf = 0
    for f, k in zip(j['faces'], j['fmat']):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(48): e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in j['mats']:
        m = D.materials.get(mn)
        if m is None: R['errors'].append('material ' + mn)
        me.materials.append(m)
    o = D.objects.new(j['name'], me); coll.objects.link(o); o['detail_v130'] = 'v1.30 c12 corner junction (2026-10-26): ' + j['name']
    xs = [v.co for v in me.vertices]
    R['added'][j['name']] = [len(me.vertices), nf, sum(len(p.vertices) - 2 for p in me.polygons)]
    R['bbox'][j['name']] = [[min(c[i] for c in xs) for i in range(3)], [max(c[i] for c in xs) for i in range(3)]]
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V130C12', len(R['added']), R['errors'])

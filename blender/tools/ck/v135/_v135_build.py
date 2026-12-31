# DO328JET v1.35 (2026-10-27, the author: "Stick shaker, side wall, and hatch all look good you can build and deploy those")
#   - side wall r1: CKPT_SidePanel_L/R (console light = sloped indentation + cup alcove, pano grid solve), CKPT_CupHolder_L/R (tray),
#     knob sets + CB panels moved, console lamps levelled under the new recess ceiling, CKPT_Liner faces behind the recess / alcove cut
#   - roof hatch lining r1: CKPT_HatchLining (recessed cover, 3 placards as LTX texture M_LTX_HATCH, finger recess)
#   - stick shaker r2: CKPT_StickShaker_L/R on the panel side of the columns (parented, keep world)
# Cloud generators: /home/claude/do328/lt (swall.py, mk_sw.py, hatch.py, hatch2.py, hatch_ltx.py, payload_v135.py), fw/shaker.py.
#   blender -b <main copy> --factory-startup --python _v135_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'added': {}, 'mesh_world': {}, 'moved': {}, 'xform': {}, 'liner_cut': None, 'errors': [], 'ltx': None}
sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
TAG = 'v1.35 (2026-10-27): '
def mat(n):
    m = D.materials.get(n)
    if m is None: R['errors'].append('material ' + n)
    return m
# ---- LTX material for the hatch placards
L = P['ltx']
if D.materials.get(L['material']) is None:
    src = D.materials[L['copy_from']]; m = src.copy(); m.name = L['material']
    img = D.images.load(L['image'], check_existing=True); img.colorspace_settings.name = 'sRGB'; img.alpha_mode = 'STRAIGHT'
    for nd in m.node_tree.nodes:
        if nd.type == 'TEX_IMAGE': nd.image = img
        if nd.type == 'UVMAP': nd.uv_map = 'UV_TEX'
    for k in list(m.keys()):
        if k.startswith('tex_'): del m[k]
    m['tex_leg'] = L['tex_leg']; m['tex_rough'] = 0.5; m['detail_v135'] = TAG + 'roof hatch placard lettering atlas'
    R['ltx'] = [m.name, img.name, list(img.size)]
def build_mesh(name, j, inv=None):
    me = D.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(inv @ Vector(v) if inv is not None else v) for v in j['verts']]; bm.verts.ensure_lookup_table()
    uvl = bm.loops.layers.uv.new(j.get('uv_name', 'UVMap'))
    nf = 0; uv = j.get('uv')
    for fi, (f, k) in enumerate(zip(j['faces'], j['fmat'])):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
            if uv is not None:
                for lp, c in zip(fc.loops, uv[fi]): lp[uvl].uv = c
            else:                                                     # planar (STA, WL) projection - flat colour materials
                for lp in fc.loops:
                    w = j['verts'][lp.vert.index]; lp[uvl].uv = (w[1], w[2])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(48): e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in j['mats']: me.materials.append(mat(mn))
    return me, nf
# ---- add (stick shakers)
for j in P['add']:
    if D.objects.get(j['name']): R['errors'].append('exists ' + j['name']); continue
    par = D.objects.get(j.get('parent')) if j.get('parent') else None
    me, nf = build_mesh(j['name'], j)
    o = D.objects.new(j['name'], me)
    for c in (par.users_collection if par else [D.collections['INT_Cockpit']]): c.objects.link(o)
    if par is not None:
        o.parent = par; o.matrix_parent_inverse = par.matrix_world.inverted()       # mesh is in world coords -> keep world
    o['detail_v135'] = TAG + j['name']
    R['added'][j['name']] = [len(me.vertices), nf, par.name if par else None]
# ---- mesh_world (replace mesh data, keep object / animation / props)
for j in P['mesh_world']:
    o = D.objects.get(j['name'])
    if o is None: R['errors'].append('missing ' + j['name']); continue
    old = o.data; oldn = old.name; inv = o.matrix_world.inverted()
    me, nf = build_mesh(oldn + '_v135', j, inv)
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = oldn
    o['detail_v135'] = TAG + 'mesh rebuilt'
    R['mesh_world'][j['name']] = [len(me.vertices), nf, [m.name if m else None for m in me.materials], [u.name for u in me.uv_layers]]
# ---- move_world (parentless roots)
for n, d in P['move_world'].items():
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    if o.parent is not None: R['errors'].append('has parent ' + n); continue
    if o.animation_data and o.animation_data.action: R['errors'].append('animated (not moved) ' + n); continue
    o.location = o.location + Vector(d); o['detail_v135'] = TAG + 'moved %s' % [round(x, 4) for x in d]; R['moved'][n] = d
# ---- xform_world (console lamps levelled + moved): mesh data transformed in world space
for n, M in P['xform_world'].items():
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n); continue
    if o.data.users != 1: R['errors'].append('shared mesh ' + n); continue
    Mw = Matrix(M); o.data.transform(o.matrix_world.inverted() @ Mw @ o.matrix_world); o.data.update()
    o['detail_v135'] = TAG + 'levelled under the recess ceiling'; R['xform'][n] = True
# ---- liner cut
LC = P['liner_cut']; o = D.objects[LC['object']]; G = LC['wall_grid']; Bg = G['bl']; ns, nz = len(Bg), len(Bg[0])
def wall(s, z):
    fs = (s - G['s0']) / G['ds']; fz = (z - G['z0']) / G['dz']
    i = min(max(int(fs), 0), ns - 2); k = min(max(int(fz), 0), nz - 2); ts = min(max(fs - i, 0), 1); tz = min(max(fz - k, 0), 1)
    return (Bg[i][k] * (1 - ts) * (1 - tz) + Bg[i + 1][k] * ts * (1 - tz) + Bg[i][k + 1] * (1 - ts) * tz + Bg[i + 1][k + 1] * ts * tz)
def inside(p, poly):
    x, y = p; c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1: c = not c
    return c
def dist(p, poly):
    best = 1e9; n = len(poly)
    for i in range(n):
        ax, ay = poly[i]; bx, by = poly[(i + 1) % n]; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-30
        t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2)); qx, qy = ax + t * dx, ay + t * dy
        best = min(best, math.hypot(p[0] - qx, p[1] - qy))
    return best
bm = bmesh.new(); bm.from_mesh(o.data); mw = o.matrix_world; kill = []
for f in bm.faces:
    W = [mw @ v.co for v in f.verts]; c = sum(W, Vector()) / len(W)
    if abs(c.x) < 0.8: continue
    side = 1 if c.x > 0 else -1
    for fp in LC['footprints']:
        poly = fp['rim_sz']; s0 = min(p[0] for p in poly) - 0.02; s1 = max(p[0] for p in poly) + 0.02
        if not (s0 < c.y < s1): continue
        pts = [(w.y, w.z) for w in W] + [(c.y, c.z)]
        if not any(inside(q, poly) or dist(q, poly) < LC['margin'] for q in pts): continue
        if any(side * w.x < wall(w.y, w.z) + fp['depth'] for w in W): kill.append(f); break
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
o['detail_v135'] = TAG + '%d faces cut behind the console-light recess / cup alcove' % len(kill); R['liner_cut'] = len(kill)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V135', R['errors'])

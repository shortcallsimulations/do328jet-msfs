# DO328JET v0.67 - painted black rings round the pitot probes (the author 2026-10-14: 'Go ahead and do the pitot bases').
# DenverAir photo DA2 (solved camera, tools/winshape/ringmeas.py): each pitot (3HG LH, 23HG RH, standby 33HG) sits in a solid black
# painted ring on the white skin - outer dia 144-148 mm, inner 114-119 mm (back-projected onto the skin, circle rms 2-3 mm); the
# Tempelhof 328-100 and SUN-AIR photos show the same ring as red / white quarter segments (operator paint), ~150 mm.  The probe's own
# base stays the small plate inside the ring (the stripped fuselage shows a rectangular mounting plate); the probes are bare metal.
# v0.67b (the author: 'those pitot bases are just painted circles not an actual ring'): paint only - a flat matte ribbon 0.3 mm off the skin,
# no side walls (v0.67a was 0.6 mm with walls and read as a raised ring); centred on the probe origin (base point on the skin, local Z =
# skin normal).  Idempotent: rebuilds PROBE_PitotRing_<L|R|STBY>.  ESTIMATED: ring sizes, black on this livery.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
OD, ID = globals().get('RING_OD', 0.146), globals().get('RING_ID', 0.116)
LIFT, SINK, N = 0.0003, 0.0, 72
R = {'made': [], 'warn': []}
mat = bpy.data.materials.get('M_PaintBlack')
if mat is None:
    mat = bpy.data.materials.new('M_PaintBlack'); mat.use_nodes = True
    b = mat.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (0.012, 0.012, 0.013, 1); b.inputs['Roughness'].default_value = 0.45; b.inputs['Metallic'].default_value = 0.0
    mat.diffuse_color = (0.012, 0.012, 0.013, 1)
mat.roughness = 0.55; mat.metallic = 0.0                      # viewport values = what msfs_export writes
dg = bpy.context.evaluated_depsgraph_get()
fb = bpy.data.objects['FUS_Body'].evaluated_get(dg); me = fb.to_mesh(); M = fb.matrix_world
bvh = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); fb.to_mesh_clear()
coll = bpy.data.collections['EXT_Nose']
for sd in ('L', 'R', 'STBY'):
    pr = bpy.data.objects.get('PROBE_Pitot_%s' % sd)
    if pr is None: R['warn'].append('no PROBE_Pitot_%s' % sd); continue
    Mp = pr.matrix_world; C = Mp.translation.copy(); ex = (Mp.to_3x3() @ Vector((1, 0, 0))).normalized(); n0 = (Mp.to_3x3() @ Vector((0, 0, 1))).normalized()
    ey = n0.cross(ex).normalized(); ex = ey.cross(n0).normalized()
    loops = []
    for rad in (OD/2, ID/2):
        top, bot = [], []
        for k in range(N):
            a = 2*math.pi*k/N; q = C + ex*rad*math.cos(a) + ey*rad*math.sin(a)
            h = bvh.ray_cast(q + n0*0.05, -n0, 0.12)
            if h[0] is None: R['warn'].append('%s: ray miss' % sd); h = (q, n0)
            p, n = h[0], h[1].normalized()
            if n.dot(n0) < 0: n = -n
            top.append(p + n*LIFT); bot.append(p - n*SINK)
        loops.append((top, bot))
    (ot, ob), (it, ib) = loops
    bm = bmesh.new()
    vo = [bm.verts.new(p) for p in ot]; vi = [bm.verts.new(p) for p in it]
    for k in range(N):
        j = (k+1) % N
        bm.faces.new((vo[k], vo[j], vi[j], vi[k]))            # painted face (no walls - paint)
    # winding: (ex, ey, n0) right-handed, k -> j counter-clockwise about n0 -> painted face along +n, walls outward / into the hole
    name = 'PROBE_PitotRing_%s' % sd
    old = bpy.data.objects.get(name)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    # move the mesh into the probe's frame so the object origin = the probe base (keeps it with move_probes-style edits)
    Mi = Mp.inverted(); mesh.transform(Mi)
    mesh.materials.append(mat)
    for p in mesh.polygons: p.use_smooth = True
    if old is not None:
        oldm = old.data; old.data = mesh
        if oldm.users == 0: bpy.data.meshes.remove(oldm)
        ob_ = old
    else:
        ob_ = bpy.data.objects.new(name, mesh); coll.objects.link(ob_)
    ob_.matrix_world = Mp.copy(); mesh.name = name
    ob_['tag'] = 'pitot_ring_v0.67'
    ob_['detail'] = ('Painted ring round the pitot probe %s (DenverAir photo: solid black, OD %.0f / ID %.0f mm, back-projected on the skin; '
                     'other operators red / white quarter segments) - flat paint %.1f mm off the skin - sizes ESTIMATED from photos' % (sd, OD*1000, ID*1000, LIFT*1000))
    R['made'].append(dict(name=name, verts=len(mesh.vertices), centre=[round(v, 4) for v in C]))
# the probes themselves are bare stainless on every photo (DenverAir, Tempelhof 328-100, SUN-AIR): plate + strut + tube from the dark
# probe materials to M_SteelBrushed (the tube mouth keeps M_InletDark).  Pitots only - AOA vanes / TAT / ice detector stay dark.
steel = bpy.data.materials['M_SteelBrushed']
for sd in ('L', 'R', 'STBY'):
    pr = bpy.data.objects.get('PROBE_Pitot_%s' % sd)
    if pr is None: continue
    me_ = pr.data
    if 'M_SteelBrushed' not in [m.name for m in me_.materials if m]: me_.materials.append(steel)
    si = [m.name if m else '' for m in me_.materials].index('M_SteelBrushed'); n_ = 0
    for p in me_.polygons:
        if me_.materials[p.material_index] and me_.materials[p.material_index].name in ('M_ProbePlate', 'M_ProbeDark'): p.material_index = si; n_ += 1
    R.setdefault('steel_faces', {})[pr.name] = n_
bpy.context.view_layer.update()
result = R

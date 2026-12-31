# DO328JET v1.40 (2026-10-27) - ceiling r1 (crew hatch lining panel to the pano size, dome light 12LJ as a frosted diffuser + lit plate
# between the vent grilles) + overhead side trim r2d (padded navy roll to the door frame) + reading light r14 (lining reshaped round the
# lamps and filled out back to the wall; 2LA455453-style lamp: dome, two knurled rings, lens) + visor rail r2 (one smooth rail where the
# pano shows it, visor group moved onto it).  the author: "Go ahead and build".  Cloud: v140/payload_v140.py.
#   blender -b <main copy> --factory-startup --python _v140_build.py -- <payload.json> <out.blend> <report.json>
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector, Matrix, kdtree
a = sys.argv[sys.argv.index('--') + 1:]; PAY, OUT, REP = a
P = json.load(open(PAY)); D = bpy.data; R = {'errors': [], 'warn': []}; TAG = P['tag']
bpy.context.scene.frame_set(0)
def obj(n):
    o = D.objects.get(n)
    if o is None: R['errors'].append('missing ' + n)
    return o
def mats_check(o, mats):
    for mn in mats:
        if D.materials.get(mn) is None: R['errors'].append('material %s (%s)' % (mn, o.name))
def build_mesh(name, verts, faces, fmat, mats, sharp_deg):
    me = D.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new(Vector(v)) for v in verts]; bm.verts.ensure_lookup_table(); nf = 0; bad = 0
    for f, k in zip(faces, fmat):
        try:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = k; fc.smooth = True; nf += 1
        except ValueError: bad += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bm.normal_update(); lim = math.radians(sharp_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > lim: e.smooth = False
    bm.to_mesh(me); bm.free()
    for mn in mats: me.materials.append(D.materials.get(mn))
    return me, nf, bad
def replace_mesh(n, j, world=True, new_mw=None):
    """new mesh data for object n; verts are world coords (world=True, converted with the object's (new) matrix) or object-local"""
    o = obj(n)
    if o is None: return
    if o.type != 'MESH': R['errors'].append('not a mesh ' + n); return
    mats_check(o, j['mats'])
    if new_mw is not None:
        if o.parent is not None: R['errors'].append('parented, cannot set matrix ' + n); return
        o.matrix_world = Matrix(new_mw); bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    V = j['verts']
    if world:
        Mi = mw.inverted(); V = [list(Mi @ Vector(v)) for v in V]
    old = o.data; nm = old.name
    me, nf, bad = build_mesh(nm + '_v140', V, j['faces'], j['fmat'], j['mats'], j.get('sharp_deg', 40.0))
    o.data = me
    if old.users == 0: D.meshes.remove(old)
    me.name = nm
    o['detail_v140'] = TAG + j.get('note', 'mesh rebuilt')
    R.setdefault('meshes', {})[n] = [len(me.vertices), nf, bad]
    if bad: R['warn'].append('%s: %d faces not created' % (n, bad))
# ---------------------------------------------------------------- 1 lining patch
def liner_patch():
    J = P['liner']; o = obj('CKPT_Liner')
    if o is None: return
    if o.matrix_world != Matrix.Identity(4) or o.modifiers: R['errors'].append('liner transform / modifiers'); return
    me = o.data; me.calc_loop_triangles(); LT = me.loop_triangles; co = me.vertices
    dl = J['del_lt']; xyz = np.array(J['del_xyz']).reshape(-1, 3, 3); dev = 0.0
    for k, t in enumerate(dl):
        p = np.array([co[i].co for i in LT[t].vertices]); dev = max(dev, float(np.abs(p - xyz[k]).max()))
    R['liner_match_dev'] = dev
    if dev > 1e-5: R['errors'].append('liner triangles do not match (%.6f)' % dev); return
    sel = set(dl); polys = sorted({LT[t].polygon_index for t in dl})
    keep = []                                                   # unselected loop tris of affected polygons, re-added as triangles
    for t in range(len(LT)):
        lt = LT[t]
        if lt.polygon_index in polys and t not in sel: keep.append((tuple(lt.vertices), lt.material_index, me.polygons[lt.polygon_index].use_smooth))
    psm = [me.polygons[p].use_smooth for p in polys]
    R['liner'] = {'del_tris': len(dl), 'del_polys': len(polys), 'keep_tris': len(keep), 'del_smooth': [sum(psm), len(psm) - sum(psm)]}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[p] for p in polys], context='FACES_ONLY')
    bm.verts.ensure_lookup_table(); nk = 0
    for vi, mi_, smo in keep:
        try:
            f = bm.faces.new([bm.verts[i] for i in vi]); f.material_index = mi_; f.smooth = smo; nk += 1
        except ValueError: R['warn'].append('keep tri exists %s' % (vi,))
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); old_v = list(bm.verts); n_old = len(old_v)
    tagl = bm.faces.layers.int.new('v140p')
    nv = [bm.verts.new(Vector(v)) for v in J['V']]; nf = 0; bad = 0
    for f in J['F']:
        try:
            fc = bm.faces.new([nv[i] for i in f]); fc.material_index = 0; fc.smooth = True; fc[tagl] = 1; nf += 1
        except ValueError: bad += 1
    # weld the patch onto the existing vertices it shares (selection boundary + unchanged corners)
    kd = kdtree.KDTree(n_old)
    for k, v in enumerate(old_v): kd.insert(v.co, k)
    kd.balance(); tmap = {}
    for v in nv:
        c, i, d = kd.find(v.co)
        if d is not None and d <= J['weld_tol']: tmap[v] = old_v[i]
    bmesh.ops.weld_verts(bm, targetmap=tmap)
    # creases inside the patch stay sharp above 60 deg (as in the approved r14 review renders: smooth by angle 60)
    bm.normal_update(); nsh = 0; lim = math.radians(60.0)
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2 and (lf[0][tagl] or lf[1][tagl]) and lf[0].normal.angle(lf[1].normal, 0) > lim: e.smooth = False; nsh += 1
    bm.faces.layers.int.remove(tagl)
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    le = [e for e in bm.edges if not e.link_faces]; bmesh.ops.delete(bm, geom=le, context='EDGES')
    bnd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bm.to_mesh(me); bm.free(); me.update()
    R['liner'].update({'patch_faces': nf, 'patch_bad': bad, 'welded': len(tmap), 'sharp_in_patch': nsh, 'loose_removed': len(loose), 'boundary_edges_after': bnd,
                       'verts': len(me.vertices), 'polys': len(me.polygons)})
    o['detail_v140'] = TAG + J['note']
liner_patch()
# ---------------------------------------------------------------- 2 lamps
for sd, objs in P['readlt'].items():
    for n, j in objs.items():
        if n.endswith('_Knob'): replace_mesh(n, dict(j, note='2LA455453-style barrel: rear + front knurled rings, index mark (RZ about the lamp axis)'), world=False, new_mw=j['matrix_world'])
        else: replace_mesh(n, dict(j, note='reading light r14 (photo size dome sunk 8 mm, lens on the photo aim)'))
# ---------------------------------------------------------------- 3 visor rail + visor group
for n, j in P['rail'].items(): replace_mesh(n, dict(j, note='visor rail r2: one smooth 18 x 10 mm C-channel along the pano rail line, windshield -> door frame'))
R['visor'] = {}
for sd, d in P['visor'].items():
    dv = Vector(d); m = obj('CKPT_Visor_%s_Mount' % sd)
    if m is not None:
        if m.parent is not None: R['errors'].append('mount parented ' + sd)
        ad = m.animation_data; nk = 0
        fcs = []
        if ad and ad.action:
            try: fcs = list(ad.action.fcurves)
            except Exception:
                for l in ad.action.layers:
                    for s in l.strips:
                        for cb in s.channelbags: fcs += list(cb.fcurves)
        for fc in fcs:
            if fc.data_path == 'location':
                for kp in fc.keyframe_points:
                    kp.co[1] += dv[fc.array_index]; kp.handle_left[1] += dv[fc.array_index]; kp.handle_right[1] += dv[fc.array_index]; nk += 1
                fc.update()
        m.location = m.location + dv; m['detail_v140'] = TAG + 'visor group moved onto visor rail r2 by (%.4f, %.4f, %.4f)' % tuple(dv)
        R['visor'][sd] = {'mount_keys': nk}
    c = obj('CKPT_Visor_%s_Car' % sd)
    if c is not None:
        Mi = c.matrix_world.inverted(); Mw = c.matrix_world
        for v in c.data.vertices: v.co = Mi @ (Mw @ v.co + dv)
        c.data.update(); c['detail_v140'] = TAG + 'carriage moved with the visor onto rail r2'
bpy.context.scene.frame_set(1); bpy.context.scene.frame_set(0)
for sd in P['visor']:
    m = D.objects.get('CKPT_Visor_%s_Mount' % sd)
    if m: R['visor'][sd]['loc_f0'] = [round(x, 4) for x in m.matrix_world.translation]
# ---------------------------------------------------------------- 4 overhead side trim r2d
for n, j in P['trim'].items(): replace_mesh(n, dict(j, note='overhead side trim r2d: padded navy roll R 34 mm on the panel edge, STA 3.600 -> door frame 4.547'))
# ---------------------------------------------------------------- 5 ceiling r1: hatch lining panel + dome light
def hatch():
    J = P['hatch']; o = obj('CKPT_HatchLining')
    if o is None: return
    me = o.data
    if len(me.polygons) != J['n_polys'] or any(len(p.vertices) != 3 for p in me.polygons): R['errors'].append('hatch lining topology changed'); return
    mw = o.matrix_world.copy(); Mi = mw.inverted(); co = me.vertices
    xyz = np.array(J['cover_xyz']).reshape(-1, 3, 3); dev = 0.0
    for k, p in enumerate(J['cover_polys']):
        q = np.array([list(mw @ co[i].co) for i in me.polygons[p].vertices])
        # the dump stores loop-triangle vertex order; compare as point sets
        dev = max(dev, float(min(np.abs(q[np.roll(np.arange(3), s)] - xyz[k]).max() for s in range(3))))
    R['hatch_match_dev'] = dev
    if dev > 1e-4: R['errors'].append('hatch cover polys do not match (%.6f)' % dev); return
    cover = set(J['cover_polys'])
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    cv = {v for p in cover for v in bm.faces[p].verts}
    dz = Vector((0, 0, J['dz']))
    for v in cv: v.co = Mi @ (mw @ v.co + dz)
    rm = [bm.faces[p] for p in range(len(bm.faces)) if p not in cover]
    bmesh.ops.delete(bm, geom=rm, context='FACES')
    bm.verts.ensure_lookup_table(); old_v = list(bm.verts); A = J['add']
    tagl = bm.faces.layers.int.new('v140h')
    nv = [bm.verts.new(Mi @ Vector(v)) for v in A['verts']]; nf = 0; bad = 0
    for f, k in zip(A['faces'], A['fmat']):
        try:
            fc = bm.faces.new([nv[i] for i in f]); fc.material_index = k; fc.smooth = True; fc[tagl] = 1; nf += 1
        except ValueError: bad += 1
    kd = kdtree.KDTree(len(old_v))
    for k, v in enumerate(old_v): kd.insert(mw @ v.co, k)
    kd.balance(); tmap = {}
    for v in nv:
        c, i, d = kd.find(mw @ v.co)
        if d is not None and d <= J['weld_tol']: tmap[v] = old_v[i]
    bmesh.ops.weld_verts(bm, targetmap=tmap)
    bm.normal_update(); lim = math.radians(30.0); nsh = 0
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2 and (lf[0][tagl] or lf[1][tagl]) and (lf[0].normal.angle(lf[1].normal, 0) > lim or lf[0].material_index != lf[1].material_index): e.smooth = False; nsh += 1
    bm.faces.layers.int.remove(tagl)
    bm.to_mesh(me); bm.free(); me.update()
    o['detail_v140'] = TAG + 'crew hatch lining panel r1: pano size (STA 4.304-4.885, BL +-0.279, latch tabs), 3 mm below the ceiling, dark gap ring, slot; recessed cover / placards moved with it'
    R['hatch'] = {'cover_polys': len(cover), 'moved_verts': len(cv), 'deleted': len(rm), 'added_faces': nf, 'bad': bad, 'welded': len(tmap), 'sharp': nsh, 'polys': len(me.polygons)}
hatch()
for n in ('CKPT_DomeLt', 'CKPT_DomeLt_Lit'): replace_mesh(n, dict(P['dome'][n], note='dome light 12LJ r1: frosted diffuser + lit plate behind the light grille between the vent grilles (TMJ Lights Fig. 5 + pano)'))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
json.dump(R, open(REP, 'w'), indent=1); print('V140', R['errors'], R['warn'][:5])

# DO328JET v1.24f glareshield v7 (the author 2026-10-25 late: "Build and deploy" after the v7 preview).
# BACKGROUND on the main file:  blender -b <MAIN> --python _v124f7_gs.py -- <gsend7.json> <NEW.blend> <MAIN path for md5>
#  - CKPT_Glareshield (centre): its section self-intersects - the navy face top and the horizontal underside rise up to 2.5 cm through the
#    straight black top ramp.  While the mesh was closed the exporter culled back faces; v1.24b's trim made it open -> double-sided -> the
#    underside showed through the top as a navy 'plateau' ('messy', 'sunken').  Now: every BASE-mesh vertex of a M_CkGlare / M_GS_Under
#    face (not on a M_GS_Top face) that lies above the highest top surface (BVH ray cast down onto the M_GS_Top faces, 2 mm inboard) is
#    lowered to 3 mm under it; obj['single_sided'] = True (exporter: back-face culling as before v1.24b).
#  - CKPT_GSEnd3_L / _R: mesh <- v7 (cloud gs_design7.py / gs_build7.py -> gsend7.json): lip on the photo's band (WL 2.9503 - 0.05 (b-0.47),
#    not down to the shadow's lower edge), flat top windshield foot -> lip top, navy face (panel end) right under the lip with a rounded
#    tip at |BL| 0.53 + black bead, light liner fascia under the lip beyond it, lip ends at the A-post (|BL| <= 0.730).  First section
#    snapped onto the clamped centre boundary.  Materials M_GS_Top / M_GS_Under / M_CkGlare / M_CkLiner.
#  - Closeouts, WSFrame: unchanged (the light lining stays, the author).
#  Then (as v124): image paths made relative, candidate saved COMPRESSED (copy), <NEW>.json = {base_md5, new_md5, ok, report}.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; GJ, NEW, MAIN = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath}
try:
    D = bpy.data; G = json.load(open(GJ))
    # ---------------------------------------------------------------- 1. centre glareshield clamp + single-sided
    o = D.objects['CKPT_Glareshield']; me = o.data; mw = o.matrix_world
    if (mw - Matrix.Identity(4)).to_3x3().median_scale > 1e-6 or mw.translation.length > 1e-6:
        R['gs_matrix'] = [list(r) for r in mw]
    names = [m.name if m else None for m in me.materials]
    iT = names.index('M_GS_Top'); iU = names.index('M_GS_Under'); iG = names.index('M_CkGlare')
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    topf = [f for f in bm.faces if f.material_index == iT]
    tverts = [mw @ v.co for v in bm.verts]
    polys = [[v.index for v in f.verts] for f in topf]
    bvh = BVHTree.FromPolygons(tverts, polys)
    ontop = {v.index for f in topf for v in f.verts}
    cand = {v.index for f in bm.faces if f.material_index in (iU, iG) for v in f.verts} - ontop
    mi = mw.inverted(); moved = []
    for i in sorted(cand):
        v = bm.verts[i]; w = mw @ v.co
        x = w.x - (0.002 if w.x > 0 else -0.002)
        hit = bvh.ray_cast(Vector((x, w.y, 3.5)), Vector((0, 0, -1)))
        if hit[0] is None: continue
        zt = hit[0].z
        if w.z > zt - 0.003:
            dz = w.z - (zt - 0.003); w2 = Vector((w.x, w.y, zt - 0.003)); v.co = mi @ w2; moved.append(round(dz, 4))
    bm.to_mesh(me); bm.free(); me.update()
    o['single_sided'] = True
    o['detail_v124f'] = ('v1.24f: face / underside lowered under the top ramp (the section self-intersected; v1.24b made it double-sided and '
                         'the underside showed through the top); single_sided restores back-face culling')
    R['gs_clamp'] = {'candidates': len(cand), 'moved': len(moved), 'max_mm': round(1000 * max(moved), 1) if moved else 0}
    # ---------------------------------------------------------------- 2. end pieces v7
    order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare', 'M_CkLiner']; mats = {n: D.materials[n] for n in order}
    for name, ob in G['objects'].items():
        obj = D.objects[name]; old = obj.data
        if obj.matrix_world != Matrix.Identity(4): raise RuntimeError(name + ' is not at the identity transform')
        me = D.meshes.new(name + '_v7'); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
        for n in order: me.materials.append(mats[n])
        me.polygons.foreach_set('material_index', [order.index(m) for m in ob['m']])
        me.validate(clean_customdata=False); me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces: f.smooth = True
        nsharp = 0
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35): e.smooth = False; nsharp += 1
        bm.to_mesh(me); bm.free(); me.update()
        obj.data = me; oldname = old.name
        if old.users == 0: D.meshes.remove(old)
        me.name = oldname
        obj['detail'] = ('Glareshield end v7 (the author 2026-10-25: photo lip band - "the shadow is getting modeled again", light lining, '
                         'panel end under the lip): tools/ck/v124f7/gs_design7.py')
        R['new_' + name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp,
                            'mats': {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(order)}}
    ok = (R['gs_clamp']['moved'] > 100 and 15 <= R['gs_clamp']['max_mm'] <= 35 and all(R['new_' + k]['f'] >= 550 for k in G['objects']))
    MD = os.path.dirname(MAIN); n = 0
    for im in D.images:
        p = im.filepath
        if p and not p.startswith('//'):
            ap = os.path.normpath(bpy.path.abspath(p))
            if ap.lower().startswith(MD.lower() + os.sep): im.filepath = '//' + ap[len(MD) + 1:]; n += 1
    R['paths_made_relative'] = n
    bpy.ops.wm.save_as_mainfile(filepath=NEW, copy=True, compress=True, relative_remap=False)
    R['base_md5'] = md5(MAIN); R['new_md5'] = md5(NEW); R['new_mb'] = round(os.path.getsize(NEW) / 2**20, 1)
    R['ok'] = bool(ok)
    if not ok: R['err'] = 'check failed'
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V124F7_GS', R.get('ok'))

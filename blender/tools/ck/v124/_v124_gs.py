# DO328JET v1.24 glareshield ends (step 1, v3 preview approved: the author 2026-10-25 "V3 looks closer. Go ahead and deploy to the sim").
# BACKGROUND on the main file:  blender -b <MAIN> --python _v124_gs.py -- <gsend3.json> <NEW.blend> <MAIN path for md5>
#  - CKPT_Glareshield: base faces outboard of |BL| 0.462 deleted (the old end: lip swinging forward to the glass); bevel weight cleared on
#    the new boundary.
#  - CKPT_GSEnd3_L / _R (new, INT_Cockpit): lip straight from the existing nose at |BL| 0.47 to the A-pillar foot (|BL| 0.785), coaming top
#    profile as the existing one (black wedge, navy plateau, black rim + nose), navy face on the glass to a rounded tip at |BL| 0.60, black
#    bead along the face's lower edge and the tip.  Geometry = cloud preview (gs_final_geo.py -> gsend3.json), first section snapped onto
#    the existing boundary.
#  - CKPT_GSCloseout_L / _R: black bead (M_GS_Top faces) deleted, navy tongue (M_CkGlare) -> M_CkLiner.
#  - CKPT_WSFrame_L / _R: bottom edge moved up the glass to WL 2.888 (no black line in the gaps under the face).
#  Then (as v123 finish): image paths under the model folder made relative, candidate saved COMPRESSED (copy, relative_remap off),
#  <NEW>.json = {base_md5, new_md5, ok, report} for _v112_swap.py.
import bpy, bmesh, sys, os, json, hashlib, time, traceback, math
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; GJ, NEW, MAIN = a[0], a[1], a[2]
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R = {'t0': time.strftime('%H:%M:%S'), 'cand_from': bpy.data.filepath}
try:
    D = bpy.data; G = json.load(open(GJ))
    # ---------------------------------------------------------------- 1. CKPT_Glareshield: delete the old ends
    o = D.objects['CKPT_Glareshield']; mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(o.data)
    kill = [f for f in bm.faces if sum(abs((mw @ v.co).x) for v in f.verts) / len(f.verts) > 0.462]
    R['gs_faces_before'] = len(bm.faces); R['gs_faces_deleted'] = len(kill)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bw = bm.edges.layers.float.get('bevel_weight_edge')
    nb = 0
    for e in bm.edges:
        if e.is_boundary and all(abs(abs((mw @ v.co).x) - 0.47) < 0.004 for v in e.verts):
            nb += 1
            if bw is not None: e[bw] = 0.0
    R['gs_boundary_edges_047'] = nb; R['gs_faces_after'] = len(bm.faces)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    # ---------------------------------------------------------------- 2. new end pieces
    coll = D.collections['INT_Cockpit']; mats = {n: D.materials[n] for n in ('M_GS_Top', 'M_GS_Under', 'M_CkGlare')}
    R['new'] = {}
    for name, ob in G['objects'].items():
        if name in D.objects: raise RuntimeError('object exists already: ' + name)
        me = D.meshes.new(name); me.from_pydata([tuple(v) for v in ob['v']], [], [tuple(f) for f in ob['f']])
        order = ['M_GS_Top', 'M_GS_Under', 'M_CkGlare']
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
        obj = D.objects.new(name, me); coll.objects.link(obj); obj.matrix_world = Matrix.Identity(4)
        obj['detail'] = ('Glareshield end v1.24 (the author 2026-10-25, 328JET photos: "no bend", "the top needs to be smooth instead of sunken"): lip '
                         'straight from |BL| 0.47 to the A-pillar foot, navy face to a rounded tip at |BL| 0.60, black bead; tools/ck/v124/gs_final_geo.py')
        R['new'][name] = {'v': len(me.vertices), 'f': len(me.polygons), 'sharp': nsharp,
                          'mats': {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(order)}}
    # ---------------------------------------------------------------- 3. closeouts
    R['closeout'] = {}
    for s in ('L', 'R'):
        o = D.objects['CKPT_GSCloseout_' + s]; me = o.data
        names = [m.name if m else None for m in me.materials]
        iT = names.index('M_GS_Top'); iG = names.index('M_CkGlare'); iL = names.index('M_CkLiner')
        bm = bmesh.new(); bm.from_mesh(me)
        kill = [f for f in bm.faces if f.material_index == iT]; nk = len(kill)
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
        nr = 0
        for f in bm.faces:
            if f.material_index == iG: f.material_index = iL; nr += 1
        bm.to_mesh(me); bm.free(); me.update()
        R['closeout'][s] = {'bead_faces_deleted': nk, 'tongue_recoloured': nr, 'faces_after': len(me.polygons)}
    # ---------------------------------------------------------------- 4. windshield frame strips
    R['wsframe'] = {}
    B0 = Vector((-0.42932243, 0.48366829, 0.76272354))
    for s, sx in (('L', 1), ('R', -1)):
        o = D.objects['CKPT_WSFrame_' + s]; mw = o.matrix_world; mi = mw.inverted(); bv = Vector((B0.x * sx, B0.y, B0.z)); n = 0
        for v in o.data.vertices:
            w = mw @ v.co
            if w.z < 2.888:
                w = w + bv * ((2.888 - w.z) / bv.z); v.co = mi @ w; n += 1
        o.data.update(); R['wsframe'][s] = n
    # ---------------------------------------------------------------- checks + save
    ok = (R['gs_faces_deleted'] > 0 and R['gs_boundary_edges_047'] >= 10 and all(v['f'] == 583 for v in R['new'].values())
          and all(c['bead_faces_deleted'] > 0 for c in R['closeout'].values()) and all(n > 0 for n in R['wsframe'].values()))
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
json.dump(R, open(NEW + '.json', 'w'), indent=1); print('V124_GS', R.get('ok'))

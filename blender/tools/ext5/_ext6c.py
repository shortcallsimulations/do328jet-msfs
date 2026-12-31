# DO328JET ext6c (the author 2026-10-21: "Yes you can remove the port and move the occluder"):
#   s3     : FUS_StaticS3_L removed - 7 cm from emergency light 1LD; the LH photos (SUN-AIR, UP-D3001, OE-LJR) show ONE fitting there (the
#            lamp); the port's 'standby static S3' identity was only inferred from Navigation Fig. 5.
#   occl   : INT_EnvOccluder (the sim's rain / snow occluder, invisible) pulled inside the skin: every vertex at most MARGIN inside the first
#            surface met going OUT from the section centre (0, y, zc(y)) along the radial line through the vertex - the skin's inner face,
#            the inner face of a closed door / hatch, or window glass (GLASS_MARGIN). Vertices already deeper inside are not moved.
#            It lay ON the outer nose skin (light patches in Blender with culling off, hairline slivers at the A-posts).
#   usage: module (run(args) -> dict) for the live apply; or background review: blender -b <main> --python _ext6c.py -- <args.json>
import bpy, math, sys, os, json, time, traceback
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
TAG = 'EXT6C_R3'
MARGIN = 0.010; GLASS_MARGIN = 0.005
def _dg(): return bpy.context.evaluated_depsgraph_get()
def _bound_bvh():
    # R2: door / hatch LEAVES only (R1 also took DOOR_MainStairs_L - the stowed stairs inside the main door - and pulled the occluder
    # up to 0.49 m in at STA 5.5); + FUS_Radome (the occluder's front ring at FR1 found no surface)
    LEAVES = ('DOOR_Main_L', 'DOOR_Service_R', 'DOOR_Baggage_L', 'HATCH_TypeIII_L', 'HATCH_TypeIII_R', 'HATCH_Roof', 'FUS_Radome')
    names = ['FUS_Fuselage'] + [o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and
                                 (o.name.startswith('GLASS_') or o.name in LEAVES)]
    V = []; P = []; own = []
    for k, n in enumerate(names):
        o = bpy.data.objects[n]; ev = o.evaluated_get(_dg()); me = ev.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]
        for p in me.polygons: P.append([b+i for i in p.vertices]); own.append(k)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False), names, own
def _zc_fn():
    fu = bpy.data.objects['FUS_Fuselage']; M = fu.matrix_world; zb = {}
    for v in fu.data.vertices:
        p = M @ v.co; k = int(math.floor(p.y/0.05)); a = zb.setdefault(k, [9e9, -9e9]); a[0] = min(a[0], p.z); a[1] = max(a[1], p.z)
    def zc(y):
        k = int(math.floor(y/0.05)); a = zb.get(k) or zb.get(k-1) or zb.get(k+1); return 0.5*(a[0]+a[1])
    return zc
def remove_s3(r):
    o = bpy.data.objects.get('FUS_StaticS3_L')
    if o is None: r['s3'] = 'already removed'; return
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me.users == 0: bpy.data.meshes.remove(me)
    r['s3'] = 'removed'
def tuck_occluder(r):
    o = bpy.data.objects['INT_EnvOccluder']
    if o.get('ext6c'): r['occl'] = 'already tucked'; return
    T, names, own = _bound_bvh(); zc = _zc_fn(); M = o.matrix_world; Mi = M.inverted(); me = o.data
    moved = 0; worst = 0.0; nohit = 0; by = {}
    for v in me.vertices:
        p = M @ v.co; c = Vector((0.0, p.y, zc(p.y))); d = p - c; L = d.length
        if L < 1e-6: continue
        d /= L
        loc, nrm, fi, t = T.ray_cast(c, d, 4.0)
        if loc is None:                                   # R3: front ring at FR1 (STA 2.05) - the skin starts at 2.052: probe 1 cm aft
            c2 = c + Vector((0.0, 0.01, 0.0)); loc, nrm, fi, t = T.ray_cast(c2, d, 4.0)
        if loc is None: nohit += 1; continue
        nm = names[own[fi]]; m = GLASS_MARGIN if nm.startswith('GLASS_') else MARGIN
        lim = t - m
        if L > lim:
            v.co = Mi @ (c + d*lim); moved += 1; worst = max(worst, L - lim); by[nm] = by.get(nm, 0) + 1
    me.update(); o['ext6c'] = TAG
    o['detail'] = str(o.get('detail', '')) + ' | ext6c: pulled inside the skin (>= 10 mm inside the inner skin / door faces, 5 mm inside the glass)'
    r['occl'] = {'verts': len(me.vertices), 'moved': moved, 'max_move_mm': round(worst*1000, 1), 'no_hit': nohit, 'by_surface': by}
def check(r):
    """occluder vertices outside (bound surface - margin + 0.5 mm) after the tuck + objects named S3 left"""
    T, names, own = _bound_bvh(); zc = _zc_fn(); o = bpy.data.objects['INT_EnvOccluder']; M = o.matrix_world; bad = 0
    for v in o.data.vertices:
        p = M @ v.co; c = Vector((0.0, p.y, zc(p.y))); d = p - c; L = d.length
        if L < 1e-6: continue
        loc, nrm, fi, t = T.ray_cast(c, d/L, 4.0)
        if loc is None: loc, nrm, fi, t = T.ray_cast(c + Vector((0.0, 0.01, 0.0)), d/L, 4.0)
        if loc is None: continue
        m = GLASS_MARGIN if names[own[fi]].startswith('GLASS_') else MARGIN
        if L > t - m + 0.0005: bad += 1
    r['check'] = {'occl_outside_margin': bad, 's3_present': bpy.data.objects.get('FUS_StaticS3_L') is not None}
def run(args=None):
    r = {'tag': TAG}
    if bpy.context.scene.frame_current != 0: bpy.context.scene.frame_set(0)
    items = (args or {}).get('items', ['s3', 'occl'])
    if 's3' in items: remove_s3(r)
    if 'occl' in items: tuck_occluder(r)
    check(r)
    return r
def review(A):
    OUT = A['out']; os.makedirs(OUT, exist_ok=True); R = {'t0': time.time()}
    try:
        s = bpy.context.scene; s.frame_set(0)
        s.render.engine = 'BLENDER_WORKBENCH'; sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
        sh.show_shadows = False; sh.show_cavity = False; sh.show_backface_culling = False     # culling OFF: shows the occluder like before
        s.render.image_settings.file_format = 'PNG'; s.view_settings.view_transform = 'Standard'
        s.render.resolution_x = 1100; s.render.resolution_y = 760; s.render.resolution_percentage = 100
        for o in bpy.data.objects:
            if o.name.startswith(('BAKE_', 'CUT', 'REF_')): o.hide_render = True
        bpy.data.objects['INT_EnvOccluder'].hide_render = False
        cd = bpy.data.cameras.new('c6cam'); cam = bpy.data.objects.new('c6cam', cd); s.collection.objects.link(cam); s.camera = cam
        def look(eye, tgt):
            e = Vector(eye); d = (Vector(tgt)-e).normalized(); q = d.to_track_quat('-Z', 'Y'); Mx = q.to_matrix().to_4x4(); Mx.translation = e; return Mx
        def shoot(tag):
            for v in A['views']:
                cam.matrix_world = look(v['eye'], v['tgt']); cd.lens = v.get('lens', 50); cd.clip_start = 0.01
                s.render.filepath = os.path.join(OUT, 'c6_%s_%s.png' % (v['name'], tag)); bpy.ops.render.render(write_still=True)
        shoot('now'); R['run'] = run(A.get('args')); shoot('new')
        bpy.data.objects.remove(cam, do_unlink=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_ext6c.blend'), copy=True)
        R['ok'] = True
    except Exception:
        R['err'] = traceback.format_exc()[-3000:]
    R['sec'] = round(time.time()-R['t0'], 1)
    json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
    print('EXT6C', R.get('ok'), R['sec'])
if __name__ == '__main__' and '--' in sys.argv:
    T0 = r"C:\dev\do328jet\blender\tools\ext5"
    if T0 not in sys.path: sys.path.insert(0, T0)
    review(json.load(open(sys.argv[sys.argv.index('--')+1])))

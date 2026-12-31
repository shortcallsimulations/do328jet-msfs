# DO328JET NS5 nose fix - REVIEW build (background on the saved main file; the main file is never saved).
# the author 10-21: the dip ahead of the windshield is an NS4b artefact -> "please rebuild and double check the height of the center ridge".
#   1. renders BEFORE (studio views + solved photo cameras, exterior only for the photo cams),
#   2. moves FUS_Fuselage (live shell, outer + inner wall) and the hidden sources FUS_Body / FUS_Barrel by the NS5 radial field
#      (R0 = NS4b, R1 = NS5; same field method as tools/ck/cr/ns_apply.py), rigid-moves skin-mounted exterior parts whose skin contact
#      moved > 0.3 mm,
#   3. checks: buttock-line slopes on the real mesh, inner wall vs cockpit parts in the changed area, UV_TEX intact, flipped faces,
#   4. renders AFTER, saves a review copy (DO328JET_review_nd5.blend).        Result -> <outdir>/nd5_report.json
# usage: blender -b <main.blend> --python _nd5_review.py -- <field.json> <views.json> <photocams.json> <outdir>
import bpy, bmesh, sys, os, json, math, time, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; FJ, VJ, PJ, OUT = argv[0], argv[1], argv[2], argv[3]
os.makedirs(OUT, exist_ok=True); T0 = time.time(); rep = {}
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
sc.display.shading.light = 'STUDIO'; STUDIO0 = sc.display.shading.studio_light
F = json.load(open(FJ)); FY = np.array(F['Y']); FTH = np.array(F['TH']); FZC = np.array(F['ZC']); FR0 = np.array(F['R0']); FR1 = np.array(F['R1'])
SKINS = ['FUS_Fuselage', 'FUS_Body', 'FUS_Barrel']
def field(W):
    x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
    ok = (y > FY[0]) & (y < FY[-1])
    i = np.clip(np.searchsorted(FY, y)-1, 0, len(FY)-2); t = np.clip((y-FY[i])/(FY[i+1]-FY[i]), 0, 1)
    zc = FZC[i]*(1-t)+FZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
    j = np.clip(np.searchsorted(FTH, th)-1, 0, len(FTH)-2); u = np.clip((th-FTH[j])/(FTH[j+1]-FTH[j]), 0, 1)
    def bil(A): return (A[i, j]*(1-u)+A[i, j+1]*u)*(1-t)+(A[i+1, j]*(1-u)+A[i+1, j+1]*u)*t
    r0 = bil(FR0); dr = np.where(ok, bil(FR1)-r0, 0.0); depth = r-r0
    dr = np.where((depth > -0.13) & (depth < 0.10), dr, 0.0)
    e = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1)
    return dr[:, None]*e, dr, depth
def world_co(o):
    me = o.data; co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); return co, M, co @ M[:3, :3].T + M[:3, 3]
def skin_bvh(name='FUS_Fuselage'):
    o = D.objects[name]; oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); t = BVHTree.FromBMesh(bm); return t, bm
def scan_lines(tag):
    """buttock-line profiles on the real outer skin: STA 2.2..3.7 step 5 mm at BL 0.15..0.85 -> slope degrees"""
    t, bm = skin_bvh(); res = {}
    for bl in (0.15, 0.3, 0.45, 0.6, 0.75):
        ys = np.arange(2.2, 3.7, 0.005); zs = []
        for y in ys:
            h = t.ray_cast(Vector((bl, y, 6.0)), Vector((0, 0, -1)))
            zs.append(h[0].z if h[0] is not None else np.nan)
        res['%.2f' % bl] = [ys[0], 0.005, [None if np.isnan(z) else round(float(z), 5) for z in zs]]
    bm.free(); return res
def clearance():
    """min gap between the inner wall and cockpit parts under the changed skin (rays down from above, 2nd hit = inner wall)"""
    t, bm = skin_bvh(); low = []; worst = []
    cols = [c for c in D.collections if c.name.startswith('INT_')]; seen = set()
    for c in cols:
        for ob in c.all_objects:
            if ob.name in seen or ob.type != 'MESH' or ob.hide_render: continue
            seen.add(ob.name)
            bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
            if max(v.y for v in bb) < 2.2 or min(v.y for v in bb) > 3.7 or max(v.z for v in bb) < 2.4: continue
            oe = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = oe.to_mesh(); n = len(m2.vertices)
            if n == 0: oe.to_mesh_clear(); continue
            co = np.empty(n*3); m2.vertices.foreach_get('co', co); oe.to_mesh_clear(); co = co.reshape(-1, 3)
            M = np.array(ob.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
            sel = (W[:, 1] > 2.2) & (W[:, 1] < 3.7) & (W[:, 2] > 2.4)
            if not sel.any(): continue
            W = W[sel][::max(1, int(sel.sum()//4000))]
            for p in W:
                h = t.ray_cast(Vector((p[0], p[1], 6.0)), Vector((0, 0, -1)))
                if h[0] is None or p[2] > h[0].z + 0.002: continue             # above the outer skin = not under it
                h2 = t.ray_cast(h[0] + Vector((0, 0, -0.0005)), Vector((0, 0, -1)), 0.2)
                if h2[0] is None: continue
                g = h2[0].z - p[2]
                if g < 0.004: worst.append((round(float(g)*1000, 1), ob.name, [round(float(v), 3) for v in p]))
    bm.free(); worst.sort(); return worst[:30]
CAM = None
def cam_obj():
    global CAM
    if CAM is None:
        cd = D.cameras.new('ND5_Cam'); CAM = D.objects.new('ND5_Cam', cd); sc.collection.objects.link(CAM); sc.camera = CAM; cd.clip_start = 0.01
    return CAM
def render_views(sfx):
    cfg = json.load(open(VJ)); cam = cam_obj(); cd = cam.data
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = True; sh.show_cavity = False; sh.show_object_outline = False
    sh.show_backface_culling = True; sh.show_shadows = False; sh.use_world_space_lighting = False
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.film_transparent = False
    cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.shift_x = cd.shift_y = 0
    for v in cfg['views']:
        eye = Vector(v['eye']); at = Vector(v['at']); f = (at-eye).normalized(); r = f.cross(Vector((0, 0, 1)))
        if r.length < 1e-6: r = Vector((1, 0, 0))
        r.normalize(); u = r.cross(f).normalized()
        cam.matrix_world = Matrix(((r.x, u.x, -f.x, eye.x), (r.y, u.y, -f.y, eye.y), (r.z, u.z, -f.z, eye.z), (0, 0, 0, 1)))
        cd.angle = math.radians(v['hfov']); sc.render.resolution_x = v.get('w', 1400); sc.render.resolution_y = int(round(v.get('w', 1400)/v['aspect']))
        sc.render.resolution_percentage = 100; sc.render.filepath = os.path.join(OUT, v['name']+'_'+sfx+'.png'); bpy.ops.render.render(write_still=True)
def render_photocams(sfx, names):
    cams = [c for c in json.load(open(PJ)) if c['name'] in names]; cam = cam_obj(); cd = cam.data
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.studio_light = 'outdoor.sl'; sh.use_world_space_lighting = True; sh.studiolight_rotate_z = 2.6
    sh.color_type = 'MATERIAL'; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    hid = []; old_sl = STUDIO0
    for o in D.objects:
        if o.type not in ('MESH', 'CURVE') or o.hide_render: continue
        cols = [c.name for c in o.users_collection]
        if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'GLASS_')) or o.get('msfs_env_occluder'):
            o.hide_render = True; hid.append(o)
    try:
        for c in cams:
            Rr = c['R']; X = Vector(Rr[0]); Yv = -Vector(Rr[1]); Zv = -Vector(Rr[2])
            M = Matrix(((X.x, Yv.x, Zv.x, 0), (X.y, Yv.y, Zv.y, 0), (X.z, Yv.z, Zv.z, 0), (0, 0, 0, 1))); M.translation = Vector(c['C']); cam.matrix_world = M
            W, H = int(c['W']), int(c['H']); sc.render.resolution_x, sc.render.resolution_y = W, H; big = max(W, H)
            cd.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'; cd.sensor_width = 36.0; cd.lens = c['f']*36.0/big
            cd.shift_x = -c['cx']/big; cd.shift_y = c['cy']/big; cd.clip_end = 2000
            sc.render.filepath = os.path.join(OUT, c['name']+'_'+sfx+'.png'); bpy.ops.render.render(write_still=True)
    finally:
        for o in hid: o.hide_render = False
        sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'; sh.use_world_space_lighting = False; sh.studio_light = old_sl
try:
    for o in D.objects:
        if o.get('msfs_env_occluder'): o.hide_render = True
    uv0 = {n: (len(D.objects[n].data.loops), D.objects[n].data.uv_layers.get('UV_TEX') is not None) for n in SKINS if D.objects.get(n)}
    me = D.objects['FUS_Fuselage'].data; me.calc_loop_triangles()
    fn0 = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', fn0); fn0 = fn0.reshape(-1, 3)
    rep['lines_before'] = scan_lines('before'); rep['clearance_lt4mm_before'] = clearance()
    render_views('before'); render_photocams('before', ['p2ns', 'p1ns'])
    # --- skin-mounted parts: contact verts within 10 mm of the outer skin where the field moves > 0.3 mm
    t, bm = skin_bvh(); rigid = {}
    for o in D.objects:
        if o.type != 'MESH' or o.name in SKINS or o.parent is not None: continue
        cols = [c.name for c in o.users_collection]
        if not any(c.startswith('EXT_') for c in cols) or o.name.startswith(('CUT', 'REF_', 'BAKE_', 'BP_', 'GLASS_', 'FUS_Dorsal', 'FUS_Belly', 'FUS_Radome', 'FUS_Aft', 'QUAD')):
            continue
        bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
        if max(v.y for v in bb) < 2.1 or min(v.y for v in bb) > 3.75 or max(v.z for v in bb) < 2.2: continue
        co, M, W = world_co(o)
        if len(W) == 0: continue
        Ws = W[::max(1, len(W)//3000)]; near = []
        for p in Ws:
            nn = t.find_nearest(Vector(p))
            if nn[0] is not None and nn[3] < 0.010: near.append(p)
        if not near: continue
        near = np.array(near); Dv, dr, _ = field(near)
        if np.abs(dr).max() > 0.0003: rigid[o.name] = [Dv.mean(0).tolist(), round(float(np.abs(dr).max())*1000, 2), len(near)]
    bm.free()
    rep['rigid'] = {k: [[round(v*1000, 2) for v in a], b, c] for k, (a, b, c) in rigid.items()}
    # --- apply the field to the skins
    moved = {}
    for n in SKINS:
        o = D.objects.get(n)
        if o is None or o.type != 'MESH': continue
        co, M, W = world_co(o); Dv, dr, depth = field(W)
        co2 = co + Dv @ np.linalg.inv(M[:3, :3]).T; o.data.vertices.foreach_set('co', co2.ravel()); o.data.update()
        moved[n] = [int((np.abs(dr) > 5e-5).sum()), round(float(dr.max())*1000, 2), round(float(dr.min())*1000, 2)]
    for n, (d, _, _) in rigid.items():
        o = D.objects[n]; o.location = o.location + Vector(d)
    rep['moved'] = moved
    bpy.context.view_layer.update()
    me = D.objects['FUS_Fuselage'].data
    fn1 = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', fn1); fn1 = fn1.reshape(-1, 3)
    dots = (fn0*fn1).sum(1); rep['faces_turned_gt20deg'] = int((dots < math.cos(math.radians(20))).sum()); rep['min_face_dot'] = round(float(dots.min()), 4)
    rep['uv'] = {n: (len(D.objects[n].data.loops), D.objects[n].data.uv_layers.get('UV_TEX') is not None) for n in SKINS if D.objects.get(n)}
    rep['uv_same'] = rep['uv'] == uv0
    rep['lines_after'] = scan_lines('after')
    rep['clearance_lt4mm'] = clearance()
    render_views('after'); render_photocams('after', ['p2ns', 'p1ns'])
    if CAM is not None: cdd = CAM.data; D.objects.remove(CAM, do_unlink=True); D.cameras.remove(cdd)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_nd5.blend'), copy=True)
    rep['ok'] = True
except Exception:
    rep['err'] = traceback.format_exc()[-3000:]
rep['sec'] = round(time.time()-T0, 1)
json.dump(rep, open(os.path.join(OUT, 'nd5_report.json'), 'w'), indent=1, default=str)
print('ND5 review', rep.get('ok'), rep['sec'])

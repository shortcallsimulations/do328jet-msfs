# Frames survey v0.91b (fix: evaluated-mesh cache cleared after each render) (2026-10-20, the author's interior squawks 1-11): READ-ONLY background job on the saved main file.
# Per view: Workbench studio render (shading wrinkles), ray-cast ID map (object per pixel), and shading stats of the faces in view:
# 'strain' = angle between a smooth face's normal and its corner normals (big = interpolated shading stretched across a crease
# = the 'wrinkled' look), n-gons, non-planar faces.  Writes <out>/<view>_mat.png, <view>_ids.png, survey.json, done.txt.
# Run: blender -b <main.blend> --python _fs_survey.py -- <views.json> <outdir>
import bpy, sys, json, math, os, time, colorsys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
VJ, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
cfg = json.load(open(VJ))
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
T0 = time.time()
log = []
def skip(ob):
    n = ob.name
    return ob.hide_render or bool(ob.get('wf_retired')) or n.startswith('CUT') or '_Click' in n or n.startswith('GLASS') or 'Glass' in n and 'DU_' in n and False
def basis(eye, at):
    f = (Vector(at) - Vector(eye)).normalized(); up = Vector((0, 0, 1))
    r = f.cross(up)
    if r.length < 1e-6: r = Vector((1, 0, 0))
    r.normalize(); u = r.cross(f).normalized(); return f, r, u
# camera
cam_data = bpy.data.cameras.new('FS_Cam'); cam = bpy.data.objects.new('FS_Cam', cam_data); sc.collection.objects.link(cam)
sc.camera = cam; cam_data.sensor_fit = 'HORIZONTAL'; cam_data.clip_start = 0.01; cam_data.clip_end = 100
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_specular_highlight = True
sh.show_cavity = False; sh.show_object_outline = False
sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False
corner_cache = {}
def eval_mesh(ob):
    k = ob.name
    if k not in corner_cache:
        oe = ob.evaluated_get(dg); me = oe.data
        try:
            cn = [Vector(c.vector) for c in me.corner_normals]
        except Exception:
            cn = None
        corner_cache[k] = (oe, me, cn)
    return corner_cache[k]
def poly_stats(ob, pi):
    oe, me, cn = eval_mesh(ob)
    if pi >= len(me.polygons): return None
    p = me.polygons[pi]
    n = p.normal; strain = 0.0
    if p.use_smooth and cn is not None:
        for li in p.loop_indices:
            d = max(-1.0, min(1.0, n.dot(cn[li]))); strain = max(strain, math.degrees(math.acos(d)))
    # non-planarity (mm) for > 3 verts
    npl = 0.0
    if p.loop_total > 3:
        c = p.center
        for vi in p.vertices: npl = max(npl, abs((me.vertices[vi].co - c).dot(n)))
    return (strain, p.loop_total, npl * 1000.0, p.use_smooth, p.area)
res = {'views': {}, 'file': bpy.data.filepath}
eye0 = cfg['eye']
for v in cfg['views']:
    t1 = time.time()
    eye, at = list(eye0), v.get('at')
    if v.get('seat'):
        o = bpy.data.objects[v['seat']]; ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
        cc = sum(ws, Vector()) / 8; at = list(cc); eye = [cc.x, cc.y - 0.75, cc.z + 0.65]
    f, r, u = basis(eye, at)
    # camera orientation: -Z along f, Y along u
    from mathutils import Matrix
    M = Matrix(((r.x, u.x, -f.x, eye[0]), (r.y, u.y, -f.y, eye[1]), (r.z, u.z, -f.z, eye[2]), (0, 0, 0, 1)))
    cam.matrix_world = M
    cam_data.angle = math.radians(v['hfov'])
    W = 1600; H = int(round(W / v['aspect']))
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, v['name'] + '_mat.png')
    bpy.ops.render.render(write_still=True)
    dg = bpy.context.evaluated_depsgraph_get(); corner_cache.clear()   # v091b: the render re-evaluates - cached meshes are freed
    # ray-cast ID map
    w = 200; h = int(round(w / v['aspect'])); t = math.tan(math.radians(v['hfov']) / 2)
    ids = []; names = {}; per = {}
    for j in range(h):
        row = []
        for i in range(w):
            x = (2 * (i + 0.5) / w - 1) * t; y = (1 - 2 * (j + 0.5) / h) * t * h / w
            d = (f + r * x + u * y).normalized(); o = Vector(eye); hitname = None
            for k in range(10):
                hit, loc, nrm, idx, ob, mw = sc.ray_cast(dg, o, d)
                if not hit: break
                if skip(ob): o = loc + d * 1e-4; continue
                hitname = ob.name
                s = poly_stats(ob, idx)
                if s:
                    P = per.setdefault(ob.name, {'px': 0, 'polys': {}, 'facing_away': 0})
                    P['px'] += 1; P['polys'][idx] = s
                    if nrm.dot(d) > 0: P['facing_away'] += 1
                break
            if hitname not in names: names[hitname] = len(names)
            row.append(names[hitname])
        ids.append(row)
    # summarise per object
    objs = {}
    for n_, P in sorted(per.items(), key=lambda kv: -kv[1]['px']):
        ps = list(P['polys'].values())
        st = [s[0] for s in ps]; ng = sum(1 for s in ps if s[1] > 4); npl = max([s[2] for s in ps] or [0])
        objs[n_] = {'px': P['px'], 'faces': len(ps), 'strain_max': round(max(st or [0]), 1),
                    'strain_gt30': sum(1 for s in st if s > 30), 'strain_gt50': sum(1 for s in st if s > 50),
                    'ngons': ng, 'nonplanar_max_mm': round(npl, 2), 'flat_faces': sum(1 for s in ps if not s[3]),
                    'px_backfacing': P['facing_away']}
    # ID map image
    img = bpy.data.images.new(v['name'] + '_ids', w, h)
    cols = {}
    for n_, k in names.items():
        if n_ is None: cols[k] = (0, 0, 0)
        else:
            hsh = (abs(hash(n_)) % 1000) / 1000.0; cols[k] = colorsys.hsv_to_rgb(hsh, 0.65, 0.95)
    px = []
    for j in range(h - 1, -1, -1):
        for i in range(w):
            c = cols[ids[j][i]]; px += [c[0], c[1], c[2], 1.0]
    img.pixels = px; img.filepath_raw = os.path.join(OUT, v['name'] + '_ids.png'); img.file_format = 'PNG'; img.save()
    res['views'][v['name']] = {'eye': eye, 'at': at, 'hfov': v['hfov'], 'aspect': v['aspect'], 'note': v.get('note', ''),
                               'objects': objs, 'legend': {n_: [round(c, 3) for c in cols[k]] for n_, k in names.items() if n_},
                               'sec': round(time.time() - t1, 1)}
    json.dump(res, open(os.path.join(OUT, 'survey.json'), 'w'), indent=1)
# whole-object stats for the listed parts
whole = {}
for n_ in cfg.get('stats', []):
    ob = bpy.data.objects.get(n_)
    if not ob or ob.type != 'MESH': continue
    oe, me, cn = eval_mesh(ob)
    st = []; ng = 0; npl = 0.0
    for p in me.polygons:
        s = poly_stats(ob, p.index); st.append(s[0]); ng += s[1] > 4; npl = max(npl, s[2])
    whole[n_] = {'faces': len(me.polygons), 'strain_gt30': sum(1 for s in st if s > 30), 'strain_gt50': sum(1 for s in st if s > 50),
                 'ngons': ng, 'nonplanar_max_mm': round(npl, 2), 'custom_normals': bool(ob.data.has_custom_normals),
                 'mods': [m.type + ':' + m.name for m in ob.modifiers]}
res['whole'] = whole; res['sec'] = round(time.time() - T0, 1)
json.dump(res, open(os.path.join(OUT, 'survey.json'), 'w'), indent=1)
open(os.path.join(OUT, 'done.txt'), 'w').write('ok %.1f s' % (time.time() - T0))

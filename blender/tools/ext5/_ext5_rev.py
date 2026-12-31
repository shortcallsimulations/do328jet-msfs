# DO328JET ext5 (exterior step 5/6 + small items) generic REVIEW runner - background Blender on the saved main file; the main file is
# never saved.
#   blender -b <main.blend> --python _ext5_rev.py -- <args.json>
# args: {"out": dir, "tools": dir (modules), "views": [{name, eye, tgt, lens, rx, ry, light, color, outline, hide: [prefix],
#        only: [names] (render only these meshes + their children), ortho: scale, wire: [names]}],
#        "phases": [{"tag": t, "module": m, "func": f, "args": {...}}]   (tag 'now' with no module = current file),
#        "dump": [{"name": obj, "box": [[x0,y0,z0],[x1,y1,z1]] or null, "tag": t}],  (world-space faces, after each phase listed in its tag)
#        "save_copy": path or null}
# Writes <out>/<view>_<tag>.jpg, report.json, done.txt.
import bpy, sys, os, json, time, traceback, importlib, math
from mathutils import Matrix, Vector
A = json.load(open(sys.argv[sys.argv.index('--')+1]))
OUT = A['out']; os.makedirs(OUT, exist_ok=True)
if A.get('tools'): sys.path.insert(0, A['tools'])
T0 = time.time(); rep = {'file': bpy.data.filepath, 'phases': {}}
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = True
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False
HR0 = {o.name: o.hide_render for o in bpy.data.objects}
cd = bpy.data.cameras.new('x5cam'); cam = bpy.data.objects.new('x5cam', cd); sc.collection.objects.link(cam); sc.camera = cam
M_WIRE = bpy.data.materials.new('x5_wire'); M_WIRE.diffuse_color = (0.02, 0.02, 0.02, 1)
def descendants(o):
    out = [o]
    for c in o.children: out += descendants(c)
    return out
def wire_obj(o):
    # wireframe twin of the EVALUATED mesh (booleans applied), all faces in the wire colour; rebuilt on every call
    old = bpy.data.objects.get('x5w_'+o.name)
    if old is not None:
        me_old = old.data; bpy.data.objects.remove(old, do_unlink=True); bpy.data.meshes.remove(me_old)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    me.materials.clear(); me.materials.append(M_WIRE)
    for p in me.polygons: p.material_index = 0
    w = bpy.data.objects.new('x5w_'+o.name, me); sc.collection.objects.link(w)
    w.matrix_world = o.matrix_world.copy()
    m = w.modifiers.new('W', 'WIREFRAME'); m.thickness = A.get('wire_th', 0.0007); m.use_even_offset = True; m.use_replace = True
    return w
def look(eye, tgt, roll=0.0):
    e = Vector(eye); d = (Vector(tgt)-e).normalized()
    q = d.to_track_quat('-Z', 'Y'); M = q.to_matrix().to_4x4()
    if roll: M = M @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    M.translation = e; return M
def render_all(tag):
    for v in A['views']:
        if v.get('tags') and tag not in v['tags']: continue
        sh.show_object_outline = bool(v.get('outline', False)); sh.light = v.get('light', 'STUDIO'); sh.color_type = v.get('color', 'MATERIAL')
        sh.show_backface_culling = bool(v.get('cull', False))               # 'cull': show what the sim's backface culling shows
        hide = tuple(v.get('hide', [])); only = v.get('only'); keep = None
        if only:
            keep = set()
            for n in only:
                o = bpy.data.objects.get(n)
                if o: keep.update(x.name for x in descendants(o))
        wires = [wire_obj(bpy.data.objects[n]) for n in v.get('wire', []) if bpy.data.objects.get(n)]
        wn = set(w.name for w in wires)
        for o in bpy.data.objects:
            if o.type not in ('MESH', 'CURVE'): continue
            if o.name.startswith('x5w_'): o.hide_render = o.name not in wn; continue
            h = HR0.get(o.name, o.hide_render)
            if hide and o.name.startswith(hide): h = True
            if keep is not None and o.name not in keep: h = True
            o.hide_render = h
        if v.get('ortho'): cd.type = 'ORTHO'; cd.ortho_scale = v['ortho']
        else: cd.type = 'PERSP'; cd.lens = v.get('lens', 50.0)
        cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.shift_x = cd.shift_y = 0.0; cd.clip_start, cd.clip_end = 0.01, 80.0
        cam.matrix_world = look(v['eye'], v['tgt'], v.get('roll', 0.0))
        sc.frame_set(int(v.get('frame', 0)))
        sc.render.resolution_x = v.get('rx', 900); sc.render.resolution_y = v.get('ry', 600); sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUT, '%s_%s.jpg' % (v['name'], tag)); bpy.ops.render.render(write_still=True)
    sc.frame_set(0)
    for o in bpy.data.objects:
        if o.name.startswith('x5w_'): o.hide_render = True
def dump(tag):
    dg = bpy.context.evaluated_depsgraph_get()
    for d in A.get('dump', []):
        if d.get('tag', tag) != tag: continue
        o = bpy.data.objects.get(d['name'])
        if o is None or o.type != 'MESH': continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
        V = [tuple(mw @ v.co) for v in me.vertices]; box = d.get('box')
        F = []; Mi = []; Sm = []
        for p in me.polygons:
            if box:
                c = mw @ p.center
                if not all(box[0][i] <= c[i] <= box[1][i] for i in range(3)): continue
            F.append(list(p.vertices)); Mi.append(p.material_index); Sm.append(bool(p.use_smooth))
        used = sorted(set(i for f in F for i in f)); remap = {i: k for k, i in enumerate(used)}
        g = {'verts': [[round(c, 6) for c in V[i]] for i in used], 'faces': [[remap[i] for i in f] for f in F], 'mat_idx': Mi, 'smooth': Sm,
             'mats': [m.name if m else None for m in me.materials], 'matrix_world': [list(r) for r in mw]}
        ev.to_mesh_clear()
        json.dump(g, open(os.path.join(OUT, 'geom_%s_%s.json' % (d.get('key', d['name']), tag)), 'w'))
try:
    for ph in A['phases']:
        t = time.time(); r = None
        if ph.get('module'):
            mod = importlib.import_module(ph['module']); importlib.reload(mod)
            r = getattr(mod, ph['func'])(ph.get('args', {}))
        bpy.context.view_layer.update()
        for o in bpy.data.objects: HR0.setdefault(o.name, o.hide_render)    # objects a phase created keep their own visibility
        dump(ph['tag']); render_all(ph['tag'])
        rep['phases'][ph['tag']] = {'result': r, 'sec': round(time.time()-t, 1)}
        json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
    for o in [o for o in bpy.data.objects if o.name.startswith('x5w_')]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    for o in bpy.data.objects:                                              # the review copy keeps the original visibility
        if o.name in HR0: o.hide_render = HR0[o.name]
    if A.get('save_copy'): bpy.ops.wm.save_as_mainfile(filepath=A['save_copy'], copy=True); rep['saved_copy'] = A['save_copy']
    rep['ok'] = True
except Exception:
    rep['err'] = traceback.format_exc()[-4000:]
rep['sec'] = round(time.time()-T0, 1)
json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
open(os.path.join(OUT, 'done.txt'), 'w').write('ok' if rep.get('ok') else 'err')

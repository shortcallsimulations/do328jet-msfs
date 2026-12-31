# DO328JET gear panel / push buttons (gearpb; from the stby v3 runner + rotx + hide_suffix): background renders (from _gs8_rend.py v3) + 'tex' {material: png} image textures for TEXTURE views.  Never saves.
#   blender -b <blend> --python _gs8_rend.py -- "<json>"   json: {"out": dir, "tag": str, "patch": optional .py, "patch_args": {},
#   "views": [{"name", "M": 4x4 cam->world (Blender camera axes), "lens", "sensor": 36, "rx", "ry", "shift": [sx, sy], "clip": [a, b],
#              "outline": bool, "light": STUDIO|FLAT, "color": MATERIAL|RANDOM|OBJECT, "hide": [name prefixes], "only": [name prefixes]}]}
import bpy, sys, json, os, time, math
from mathutils import Matrix
A = json.loads(sys.argv[sys.argv.index('--')+1])
t0 = time.time(); log = {"tag": A["tag"], "file": bpy.data.filepath}
if A.get("patch"):
    g = {"__name__": "__gs8_patch__", "ARGS": A.get("patch_args", {})}
    exec(open(A["patch"], encoding="utf-8").read(), g); log["patch"] = g.get("RESULT")
sc = bpy.context.scene
for mn, png in (A.get("tex") or {}).items():                    # gauge pages as image textures on the dial materials (review only)
    m = bpy.data.materials.get(mn)
    if not m: continue
    m.use_nodes = True; nt = m.node_tree; img = bpy.data.images.load(png)
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn
    bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    if bs: nt.links.new(tn.outputs['Color'], bs[0].inputs['Base Color'])
for pre, mn in (A.get("drop_mat") or []):                      # review renders: remove faces of a material (cover glass)
    import bmesh
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(pre): continue
        me = o.data; ids = [i for i, m_ in enumerate(me.materials) if m_ and m_.name == mn]
        if not ids: continue
        if me.users > 1: o.data = me = me.copy()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in ids], context='FACES'); bm.to_mesh(me); bm.free()
for key, ax in (("rotz", 'Z'), ("rotx", 'X')):                 # pose a node about its local Z / X (OFF flag retracted, gear lever UP)
    for nm, deg in (A.get(key) or {}).items():
        o = bpy.data.objects.get(nm)
        if o: o.matrix_basis = o.matrix_basis @ Matrix.Rotation(math.radians(deg), 4, ax)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = 'WORLD'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
sc.view_settings.view_transform = 'Standard'
HR0 = {o.name: o.hide_render for o in bpy.data.objects}       # v3: original render visibility
cd = bpy.data.cameras.new('gs8cam'); cam = bpy.data.objects.new('gs8cam', cd); sc.collection.objects.link(cam); sc.camera = cam
for v in A["views"]:
    sh.show_object_outline = bool(v.get("outline", False)); sh.light = v.get("light", "STUDIO"); sh.color_type = v.get("color", "MATERIAL")
    hide = tuple(v.get("hide", [])); only = tuple(v.get("only", [])); hsuf = tuple(v.get("hide_suffix", A.get("hide_suffix", [])))
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE'):
            h = (bool(hide) and o.name.startswith(hide)) or (bool(only) and not o.name.startswith(only)) or (bool(hsuf) and o.name.endswith(hsuf))
            o.hide_render = HR0.get(o.name, False) or h          # keep the file's hidden (retired) parts hidden
    cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = v.get("sensor", 36.0); cd.lens = v["lens"]
    cd.shift_x, cd.shift_y = v.get("shift", [0.0, 0.0]); cd.clip_start, cd.clip_end = v.get("clip", [0.01, 30.0])
    cam.matrix_world = Matrix(v["M"])
    sc.render.resolution_x = v["rx"]; sc.render.resolution_y = v["ry"]; sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(A["out"], "%s_%s.jpg" % (A["tag"], v["name"]))
    bpy.ops.render.render(write_still=True)
log["t"] = round(time.time()-t0, 1)
json.dump(log, open(os.path.join(A["out"], "%s_log.json" % A["tag"]), "w"), indent=1)

# FGP final pass (v0.87 review): background renders of the guidance panel.  Run:
#   blender -b <blend> --python _fgp7_rend.py -- "<json>"   json: {"out": dir, "tag": str, "patch": optional .py to exec first, "views": [...]}
# Never saves the .blend.
import bpy, sys, json, math, os, time
from mathutils import Matrix, Vector
A = json.loads(sys.argv[sys.argv.index('--')+1])
t0 = time.time(); log = {"tag": A["tag"], "file": bpy.data.filepath}
if A.get("patch"):
    g = {"__name__": "__fgp7_patch__", "ARGS": A.get("patch_args", {})}
    exec(open(A["patch"], encoding="utf-8").read(), g)
    log["patch"] = g.get("RESULT")
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False
sh.show_specular_highlight = True
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
fg = bpy.data.objects['GS_FGP']; M = fg.matrix_world.copy()
cd = bpy.data.cameras.new('fgp7cam'); cam = bpy.data.objects.new('fgp7cam', cd); sc.collection.objects.link(cam); sc.camera = cam
def lit(on):
    for o in bpy.data.objects:
        if o.name.startswith('GS_FGP_') and (o.name.endswith('_Lit') or o.name.endswith('_BarLit')):
            o.hide_render = not on
for v in A["views"]:
    lit(v.get("lit", False))
    if v["kind"] == "front":
        cx, cy, w, h, ppm = v["cx"], v["cy"], v["w"], v["h"], v.get("ppm", 10)
        cd.type = 'ORTHO'; cd.ortho_scale = max(w, h)/1000.0
        cd.clip_start = 0.06; cd.clip_end = 0.2
        cam.matrix_world = M @ Matrix.Translation((cx/1000.0, cy/1000.0, 0.10))
        sc.render.resolution_x = int(round(w*ppm)); sc.render.resolution_y = int(round(h*ppm)); sc.render.resolution_percentage = 100
    else:   # perspective from a world eye point at a local FGP target
        cd.type = 'PERSP'; cd.lens = v.get("lens", 50); cd.sensor_width = 36; cd.clip_start = 0.01; cd.clip_end = 20
        eye = Vector(v["eye"]); tgt = M @ Vector((v["tx"]/1000.0, v["ty"]/1000.0, 0.005))
        dvec = (tgt - eye).normalized(); q = dvec.to_track_quat('-Z', 'Y')
        cam.matrix_world = Matrix.Translation(eye) @ q.to_matrix().to_4x4()
        sc.render.resolution_x = v.get("rx", 1600); sc.render.resolution_y = v.get("ry", 1000); sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(A["out"], "%s_%s.jpg" % (A["tag"], v["name"]))
    bpy.ops.render.render(write_still=True)
log["t"] = round(time.time()-t0, 1)
json.dump(log, open(os.path.join(A["out"], "%s_log.json" % A["tag"]), "w"), indent=1)

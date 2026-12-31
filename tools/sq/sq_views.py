# v1.99SQ review renders (background, read only, nothing saved): Workbench, material colours.  Run on the main (before) and the candidate.
#   blender -b <file.blend> --python sq_views.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'renders': [], 'src': D.filepath}
try:
    sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.show_object_outline = True; sh.object_outline_color = (0.1, 0.1, 0.1)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1200, 900, 100
    sc.view_settings.view_transform = 'Standard'
    w = D.worlds.new('W'); sc.world = w; w.color = (0.75, 0.78, 0.82)
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam
    ASU = [o for o in D.objects if o.name.startswith('GSE_ASU')]; GPU = [o for o in D.objects if o.name.startswith('GSE_GPU')]
    def gse(asu, gpu):
        for o in ASU: o.hide_render = not asu
        for o in GPU: o.hide_render = not gpu
    def persp(nm, f, loc, tgt, fov):
        sc.frame_set(f); cd.type = 'PERSP'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 60
        cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True); R['renders'].append(nm)
    # O2 bottle / service doors (RH lower fuselage)
    gse(False, False)
    persp('o2_open', 100, (-2.55, 12.75, 0.95), (-1.10, 12.55, 1.45), 38)
    persp('o2_open_hinge', 100, (-1.95, 11.85, 1.05), (-1.15, 12.40, 1.45), 30)
    persp('o2_half', 50, (-2.55, 12.75, 0.95), (-1.10, 12.55, 1.45), 38)
    persp('o2_closed', 0, (-2.55, 12.75, 0.95), (-1.10, 12.55, 1.45), 38)
    # HP ground-air connection (tail-cone keel)
    persp('hp_closed', 0, (0.55, 20.95, 1.85), (0.0, 20.25, 2.50), 32)
    persp('hp_swing30', 30, (0.55, 20.95, 1.85), (0.0, 20.25, 2.50), 32)
    persp('hp_open', 100, (0.55, 20.95, 1.85), (0.0, 20.25, 2.50), 32)
    persp('hp_open_below', 100, (0.18, 20.12, 1.85), (0.0, 20.245, 2.50), 28)
    gse(True, False)
    persp('hp_cart_hose', 100, (0.75, 20.85, 1.70), (0.0, 20.25, 2.35), 40)
    # GPU plug (LH nose, door open)
    gse(False, True)
    persp('gpu_plug_fwd', 100, (1.85, 3.35, 1.55), (1.05, 4.05, 1.86), 28)
    persp('gpu_plug_aft', 100, (1.85, 4.85, 1.60), (1.05, 4.05, 1.86), 28)
    persp('gpu_route', 100, (3.6, 3.1, 1.7), (1.35, 3.85, 1.20), 45)
    gse(False, False)
    persp('gpu_door_no_cart', 100, (1.85, 3.35, 1.55), (1.05, 4.05, 1.86), 28)
    sc.frame_set(0)
except Exception:
    R['error'] = traceback.format_exc()
json.dump(R, open(os.path.join(OUT, 'views.json'), 'w'), indent=1, default=str)
print('SQ_VIEWS done')

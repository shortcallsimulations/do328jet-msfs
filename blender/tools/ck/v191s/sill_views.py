# Main-door sill review renders (read-only, background; same look as dr_views3: Workbench, but TEXTURE colours so the livery shows):
#   blender -b <blend> --python sill_views.py -- <out_dir> <tag>
import bpy, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    if o.name.startswith('DOOR_Main'): continue
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder')): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = False
sh.color_type = 'TEXTURE'; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
sh.show_cavity = False                                                     # r2: no cavity outlines (they mark every mesh boundary, the sim draws none)
# the livery on the FUSELAGE-set skin: M_Blockout shows the package albedo on UV_TEX (render only, in memory)
_img = D.images.load(r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG")
_m = D.materials['M_Blockout']; _m.use_nodes = True; _nt = _m.node_tree
_tx = _nt.nodes.new('ShaderNodeTexImage'); _tx.image = _img; _uv = _nt.nodes.new('ShaderNodeUVMap'); _uv.uv_map = 'UV_TEX'
_nt.links.new(_uv.outputs['UV'], _tx.inputs['Vector']); _nt.nodes.active = _tx
sh.background_type = 'VIEWPORT'; sh.background_color = (0.30, 0.33, 0.38)
cd = D.cameras.new('RVS'); cam = D.objects.new('RVS', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.01; cd.clip_end = 80
def shot(name, eye, tgt, lens, fr=0, w=1400, h=1050):
    sc.frame_set(fr); cam.location = Vector(eye); cam.rotation_mode = 'XYZ'; cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
shot('closed_low', (2.4, 5.2, 1.30), (0.93, 5.50, 1.71), 50)            # the squawk view: under the closed door, slightly from below
shot('closed_mid', (5.5, 4.2, 1.55), (0.95, 5.50, 1.90), 35)            # a few metres out
shot('closed_aft', (2.2, 6.9, 1.45), (0.93, 5.45, 1.72), 45)            # along the sill from aft
shot('open_sill', (2.3, 5.05, 2.45), (0.92, 5.48, 1.72), 32, fr=100)    # door open: the threshold from the stairs' side, above
shot('open_low', (2.6, 4.6, 1.35), (0.92, 5.50, 1.74), 38, fr=100)      # door open: the sill from below / forward
shot('cabin_out', (0.05, 5.48, 2.62), (1.6, 5.48, 1.75), 18, fr=100)    # from inside, looking out over the sill
print('SILL_VIEWS_DONE')

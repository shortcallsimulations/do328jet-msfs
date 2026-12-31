# Nose centre-ridge check renders (background, read only, nothing saved): Cycles on the CPU (no GPU), white override material,
# one sun.  blender -b <main> --python nose_render.py -- <out dir>
import bpy, sys, os, math, json, traceback
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'renders': []}
try:
    sc.frame_set(0)
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'Standard'
    for o in D.objects:
        if o.name.startswith('GSE_'): o.hide_render = True
    m = D.materials.new('NOSE_White'); m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Base Color'].default_value = (0.82, 0.82, 0.82, 1); bs.inputs['Roughness'].default_value = 0.35
    bpy.context.view_layer.material_override = m
    w = D.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (0.35, 0.45, 0.6, 1); bg.inputs[1].default_value = 0.35
    ld = D.lights.new('SUN', 'SUN'); ld.energy = 3.5; ld.angle = math.radians(0.6); sun = D.objects.new('SUN', ld); sc.collection.objects.link(sun)
    cd = D.cameras.new('RC'); cam = D.objects.new('RC', cd); sc.collection.objects.link(cam); sc.camera = cam
    def shot(nm, eye, tgt, lens, res, light_from):
        Lv = Vector(light_from).normalized(); sun.rotation_euler = (-Lv).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = 0.05; cd.clip_end = 200
        cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True); R['renders'].append(nm)
    # light from the aircraft's RH, forward and high (as the top-down photo: RH half of the nose lit)
    LR = (-0.65, -0.45, 0.62); LL = (0.65, -0.45, 0.62)
    shot('nose_top_like_photo', (0, -6.5, 9.0), (0, 4.0, 2.5), 50, (900, 1200), LR)
    shot('nose_top_close', (0, -1.6, 5.6), (0, 2.55, 2.45), 50, (1200, 1000), LR)
    shot('nose_top_close_L', (0, -1.6, 5.6), (0, 2.55, 2.45), 50, (1200, 1000), LL)
    shot('nose_headon_low', (0, -16, 2.95), (0, 3.0, 2.70), 220, (1200, 900), LR)
    shot('nose_side_3q', (2.6, 0.2, 3.6), (0, 2.6, 2.5), 50, (1200, 900), (-0.3, -0.6, 0.75))
except Exception:
    R['error'] = traceback.format_exc()
json.dump(R, open(os.path.join(OUT, 'nose.json'), 'w'), indent=1)
print('NOSE done')

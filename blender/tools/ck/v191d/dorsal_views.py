# Dorsal fin review renders (read-only, background Cycles): blender -b <blend> --python dorsal_views.py -- <out_dir> <tag>
# One glossy white paint override on every visible exterior object (shape / shading only), the logo light as in systems.cfg lightdef.9
# (left HT, (1.0, 21.40, 7.01) m; aimed down the fin onto the dorsal root, wide cone) for the night views, a low raking sun for the rake views, a soft sky for the day view.
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_', 'CAB_', 'CKPT_', 'OH_', 'PED_', 'BAG_', 'LIGHT_')) or o.type in ('LIGHT',): o.hide_render = True
    if o.type == 'CAMERA': o.hide_render = True
# render setup
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 96; cy.use_denoising = True; cy.max_bounces = 4
dev = 'CPU'
try:
    cp = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            cp.compute_device_type = t; cp.get_devices()
            ds = [d for d in cp.devices if d.type == t]
            if ds:
                for d in cp.devices: d.use = (d.type == t)
                dev = t; break
        except Exception: pass
    cy.device = 'GPU' if dev != 'CPU' else 'CPU'
except Exception as e: print('device', e)
print('DEVICE', dev)
sc.render.resolution_percentage = 100; sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
# paint override
m = D.materials.new('RV_Paint'); m.use_nodes = True; bs = m.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (0.80, 0.80, 0.80, 1); bs.inputs['Roughness'].default_value = 0.28
try: bs.inputs['Coat Weight'].default_value = 0.3
except Exception: pass
bpy.context.view_layer.material_override = m
# world + lights
w = D.worlds.new('RV_World'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
def world(col, strength): bg.inputs['Color'].default_value = (*col, 1); bg.inputs['Strength'].default_value = strength
ld = D.lights.new('RV_Logo', 'SPOT'); ld.energy = 4000; ld.spot_size = math.radians(120); ld.spot_blend = 0.4; ld.shadow_soft_size = 0.03
logo = D.objects.new('RV_Logo', ld); sc.collection.objects.link(logo); logo.location = (1.0, 21.40, 7.01)
logo.rotation_euler = (Vector((0.2, 18.9, 4.8)) - logo.location).to_track_quat('-Z', 'Y').to_euler()
logoR = D.objects.new('RV_LogoR', ld); sc.collection.objects.link(logoR); logoR.location = (-1.0, 21.40, 7.01)   # lightdef.10
logoR.rotation_euler = (Vector((-0.2, 18.9, 4.8)) - logoR.location).to_track_quat('-Z', 'Y').to_euler()
sd = D.lights.new('RV_Sun', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(0.5)
sun = D.objects.new('RV_Sun', sd); sc.collection.objects.link(sun)
def setsun(az, el):   # light coming FROM azimuth az (deg, 0 = from the nose (-Y), 90 = from the left (+X)), elevation el
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
cd = D.cameras.new('RVD'); cam = D.objects.new('RVD', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 120
def shot(name, eye, tgt, lens, mode, w=1400, h=1000):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    if mode == 'night': world((0.02, 0.025, 0.035), 0.15); logo.hide_render = logoR.hide_render = False; sun.hide_render = True
    elif mode == 'rake': world((0.30, 0.33, 0.38), 0.15); logo.hide_render = logoR.hide_render = True; sun.hide_render = False; setsun(70, 8)
    elif mode == 'rake2': world((0.30, 0.33, 0.38), 0.15); logo.hide_render = logoR.hide_render = True; sun.hide_render = False; setsun(120, 10)
    else: world((0.55, 0.62, 0.75), 0.8); logo.hide_render = logoR.hide_render = True; sun.hide_render = False; setsun(60, 35)
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
shot('night_scr', (9.0, 12.5, 8.0), (0.1, 19.0, 5.2), 45, 'night')        # about the author's screenshot view (left side, ahead, above)
shot('night_close', (3.2, 16.6, 5.4), (0.15, 18.7, 4.5), 40, 'night')    # the fin root, close
shot('rake_side', (6.0, 18.4, 4.5), (0.2, 18.4, 4.4), 32, 'rake')         # square-on side, sun low from ahead-left
shot('rake_close', (3.2, 16.6, 5.4), (0.15, 18.7, 4.5), 40, 'rake2')     # fin root, sun low from behind-left
shot('day_side', (7.0, 15.5, 5.5), (0.2, 17.8, 4.5), 35, 'day')
shot('night_R', (-9.0, 12.5, 8.0), (-0.1, 19.0, 5.2), 45, 'night')       # right side (lightdef.10)
shot('rake_junc', (1.7, 18.0, 5.7), (0.08, 19.15, 5.25), 50, 'rake2')    # the fin junction top (the notch), close
shot('day_top', (0.0, 18.2, 9.0), (0.0, 18.2, 4.3), 45, 'day')            # plan view from above
print('DORSAL_VIEWS_DONE')

# Cargo door opening review renders (read-only, background Cycles): blender -b <blend> --python cargo_views.py -- <out_dir> <tag>
# Door open (frame 100), the file's own materials, daylight from the left + a soft lamp inside the hold.  Nothing is saved.
import bpy, sys, os, math, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene
print('VIEWS start', time.strftime('%H:%M:%S'), flush=True)
sc.frame_set(100)
print('VIEWS frame set', time.strftime('%H:%M:%S'), flush=True)
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'CUT_', 'CUTC_', 'LIGHT_')) or o.name == 'INT_EnvOccluder' or o.type in ('LIGHT', 'CAMERA'): o.hide_render = True
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 96; cy.use_denoising = True; cy.max_bounces = 6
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
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
w = D.worlds.new('RV_World'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.55, 0.62, 0.75, 1); bg.inputs['Strength'].default_value = 1.0
sd = D.lights.new('RV_Sun', 'SUN'); sd.energy = 3.5; sd.angle = math.radians(1)
sun = D.objects.new('RV_Sun', sd); sc.collection.objects.link(sun)
dv = Vector((0.8, -0.3, 0.5)).normalized(); sun.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
ad = D.lights.new('RV_Hold', 'AREA'); ad.energy = 60; ad.size = 0.6
hold = D.objects.new('RV_Hold', ad); sc.collection.objects.link(hold); hold.location = (0.0, 16.4, 3.35)
cd = D.cameras.new('RVC'); cam = D.objects.new('RVC', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 100
def shot(name, eye, tgt, lens, w=1200, h=900):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
    print('VIEWS', name, time.strftime('%H:%M:%S'), flush=True)
shot('fwd_edge_aft', (2.3, 16.9, 2.45), (1.08, 15.34, 2.45), 45)         # the forward edge from aft-outboard, ~2 m
shot('fwd_edge_close', (1.75, 15.95, 2.6), (1.10, 15.335, 2.45), 50)     # forward edge, close
shot('opening', (4.2, 16.4, 2.2), (0.9, 15.8, 2.5), 35)                  # the opening, ~3.5 m
shot('header', (1.9, 15.8, 1.6), (0.82, 15.78, 3.33), 40)                # the header from below
print('CARGO_VIEWS_DONE', flush=True)

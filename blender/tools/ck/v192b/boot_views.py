# Wing boot UV review renders (read-only, background Cycles): blender -b <blend> --python boot_views.py -- <out_dir> <tag>
# The boots and WING_Main get the shipped wing livery map (PackageSources DO328_WNG_ALBD.PNG on UV_TEX, full res); everything else a plain
# light grey.  Day sky + sun from ahead so the boot leading edges are lit as in the author's front shot.  Nothing is saved.
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, TAG = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
TEX = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_WNG_ALBD.PNG"
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
for o in D.objects:
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_', 'CAB_', 'CKPT_', 'OH_', 'PED_', 'BAG_', 'LIGHT_', 'CUT_')) or o.type in ('LIGHT', 'CAMERA'):
        o.hide_render = True
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 64; cy.use_denoising = True; cy.max_bounces = 4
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
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
grey = D.materials.new('RV_Grey'); grey.use_nodes = True; b = grey.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value = (0.7, 0.7, 0.7, 1); b.inputs['Roughness'].default_value = 0.45
wng = D.materials.new('RV_WNG'); wng.use_nodes = True; nt = wng.node_tree; b = nt.nodes.get('Principled BSDF')
b.inputs['Roughness'].default_value = 0.4
im = D.images.load(TEX); im.colorspace_settings.name = 'sRGB'
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = im; tx.interpolation = 'Linear'
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV_TEX'
nt.links.new(uvn.outputs['UV'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
TEXD = ('WING_Main', 'WING_DeiceBoot_L', 'WING_DeiceBoot_R')
for o in D.objects:
    if o.type != 'MESH' or o.hide_render: continue
    m = wng if o.name in TEXD else grey
    for s in o.material_slots: s.link = 'OBJECT'; s.material = m
w = D.worlds.new('RV_World'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.55, 0.62, 0.75, 1); bg.inputs['Strength'].default_value = 0.8
sd = D.lights.new('RV_Sun', 'SUN'); sd.energy = 4.0; sd.angle = math.radians(0.5)
sun = D.objects.new('RV_Sun', sd); sc.collection.objects.link(sun)
az, el = 20, 30   # from ahead (-Y), a little from the left, 30 deg up
dv = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
sun.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
cd = D.cameras.new('RVB'); cam = D.objects.new('RVB', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.05; cd.clip_end = 200
def shot(name, eye, tgt, lens, w=1400, h=900):
    cam.location = Vector(eye); cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = lens; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{name}.png'); bpy.ops.render.render(write_still=True)
shot('front_far', (0.0, -14.0, 3.4), (0.0, 8.9, 3.7), 55)              # the whole front, ~23 m (as the author's front shot)
shot('front_L', (2.6, 1.5, 3.5), (2.3, 8.9, 3.85), 40)                 # left root + pylon from ahead, ~7.5 m
shot('root_L', (1.55, 7.2, 4.05), (1.15, 8.95, 3.88), 50)              # left root extension, close
shot('bridge_L', (3.75, 7.3, 4.15), (3.55, 9.2, 3.87), 50)             # left pylon bridge, close
shot('front_R', (-2.6, 1.5, 3.5), (-2.3, 8.9, 3.85), 40)               # right root + pylon from ahead
shot('root_end', (1.50, 7.95, 4.12), (1.00, 8.95, 3.92), 70)           # the boot's root end at the fuselage, very close
shot('root_end_R', (-1.50, 7.95, 4.12), (-1.00, 8.95, 3.92), 70)
print('BOOT_VIEWS_DONE')

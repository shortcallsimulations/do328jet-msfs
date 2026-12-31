# Photo match: render the model (main door OPEN, frame 100) from solved photo cameras, read-only, background.
# r4 (2026-11-21, door hinge-end look fix): the full pass is textured (default livery fuselage albedo on M_Blockout, this session only) so the
# fuselage-paint decal DOOR_MainGapDecal_L shows; the decal gets its own colour (navy) in the door pass.
#   blender -b <blend> --python pm_render_r4.py -- <pm_cam.json> <out_dir> <texture png>
# r3 (2026-11-21, current main): + the door-area parts added since (FUS_DoorJambMain_L v1.96, FUS_DoorSillMain_L v1.91s) in the door pass;
# ground equipment (GSE_*), bake sources (BAKE_*) and the HP connector opening hidden.
#   blender -b <blend> --python pm_render.py -- <pm_cam.json> <out_dir>
# r2: other animations dropped (door only at frame 100).  Per camera: <key>_full.png (whole model, Workbench, transparent film) and <key>_door.png (door-area objects only, flat object colours +
# outline, transparent).  Rendered UNDISTORTED with overscan; the photo's k1 is applied afterwards (cloud).
import bpy, sys, os, json
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]; CAM = json.load(open(a[0])); OUT = a[1]; TEX = a[2]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
# only the main door is posed: every other animation (nacelle cowls, gear doors ...) is dropped IN MEMORY so they stay at frame 0
for o in D.objects:
    if o.name.startswith('DOOR_Main'): continue
    for ad in (o.animation_data, getattr(getattr(o.data, 'shape_keys', None), 'animation_data', None)):
        if ad is not None: ad.action = None
sc.frame_set(100)
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'
sh.show_shadows = False; sh.color_type = 'MATERIAL'; sc.display.render_aa = '8'; sc.render.resolution_percentage = 100
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
for o in D.objects:
    if o.name.startswith(('COLLISION_', 'REF_', 'INT_EnvOccluder', 'GSE_', 'FUS_HpAirRecess')) or any(c.name.startswith('BAKE') for c in o.users_collection): o.hide_render = True
img = D.images.load(TEX, check_existing=True); _m = D.materials['M_Blockout']; _m.use_nodes = True; _nt = _m.node_tree
_tn = _nt.nodes.new('ShaderNodeTexImage'); _tn.image = img; _nt.nodes.active = _tn
_bs = next(x for x in _nt.nodes if x.type == 'BSDF_PRINCIPLED'); _nt.links.new(_tn.outputs['Color'], _bs.inputs['Base Color'])
cd = D.cameras.new('PM'); cam = D.objects.new('PM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.clip_start = 0.02; cd.clip_end = 200
RS = CAM['render']; S = RS['scale']; OV = RS['overscan']
DOOR = ('DOOR_Main', 'FUS_DoorFrameMain_L', 'FUS_DoorJambMain_L', 'FUS_DoorSillMain_L')
COLS = {'DOOR_MainRails_L': (1.0, 0.15, 0.75, 1), 'DOOR_MainStairs_L': (1.0, 0.82, 0.0, 1), 'DOOR_MainFlipStep_L': (1.0, 0.45, 0.0, 1),
        'DOOR_MainStepLights_L': (1, 1, 1, 1), 'FUS_DoorFrameMain_L': (0.0, 0.85, 0.85, 1), 'DOOR_Main_L': (0.3, 1.0, 0.3, 1),
        'DOOR_MainStructure_L': (0.45, 0.55, 1.0, 1), 'FUS_DoorJambMain_L': (0.0, 0.85, 0.85, 1), 'FUS_DoorSillMain_L': (0.0, 0.85, 0.85, 1), 'DOOR_MainGapDecal_L': (0.08, 0.12, 0.45, 1)}
def setcam(c):
    R = c['rot']; L = c['loc']
    cam.matrix_world = Matrix(((R[0][0], R[0][1], R[0][2], L[0]), (R[1][0], R[1][1], R[1][2], L[1]), (R[2][0], R[2][1], R[2][2], L[2]), (0, 0, 0, 1)))
    W, H = round(c['W'] * S * OV), round(c['H'] * S * OV); sc.render.resolution_x, sc.render.resolution_y = W, H
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.lens = c['f_px'] * S / W * 36.0
    cd.shift_x = c['pp'][0] * S / W; cd.shift_y = -c['pp'][1] * S / W
    return W, H
vis0 = {o.name: o.hide_render for o in D.objects}
info = {}
for key, c in CAM.items():
    if key == 'render': continue
    W, H = setcam(c)
    for o in D.objects: o.hide_render = vis0[o.name]
    sh.color_type = 'TEXTURE'; sh.show_object_outline = False
    sc.render.filepath = os.path.join(OUT, key + '_full.png'); bpy.ops.render.render(write_still=True)
    for o in D.objects:
        if not o.name.startswith(DOOR): o.hide_render = True
        else: o.color = COLS.get(o.name, (0.8, 0.8, 0.8, 1))
    sh.color_type = 'OBJECT'; sh.show_object_outline = True; sh.object_outline_color = (0, 0, 0)
    sc.render.filepath = os.path.join(OUT, key + '_door.png'); bpy.ops.render.render(write_still=True)
    info[key] = {'W': W, 'H': H, 'lens': cd.lens, 'door_objs': sorted(o.name for o in D.objects if o.name.startswith(DOOR) and not vis0[o.name])}
for o in D.objects: o.hide_render = vis0[o.name]
json.dump(info, open(os.path.join(OUT, 'render_info.json'), 'w'), indent=1)
print('PM_RENDER_DONE')

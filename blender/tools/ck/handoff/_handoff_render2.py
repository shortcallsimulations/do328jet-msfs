# Review renders of the hand-off package v2: KEEP red, FREE green, KEEP - REMODEL ALLOWED orange (handoff_reshape = 1), click spots
# as wireframes (pink; yellow = may be resized, handoff_reshape = 2).  Background, opens a hand-off .blend read-only, NOTHING SAVED.
# Linked halves (split files): shown in grey if Blender lets us recolour linked objects, else in their own colours; hidden with show_linked 0.
# usage: blender -b <file.blend> --factory-startup --python _handoff_render2.py -- <out_dir> <keep_list.json> <views|all> <show_linked 0|1> <prefix>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, KL, VSEL, SHOWL, PFX = a[0], a[1], a[2], a[3] == '1', a[4]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
why = {r['object']: (r['handoff'], (r.get('why') or '').lower()) for r in json.load(open(KL, encoding='utf-8'))}
KEEP, FREE, CLICK, ORANGE, YEL, GREY = (0.95, 0.20, 0.17, 1), (0.36, 0.82, 0.43, 1), (1.0, 0.62, 0.62, 1), (1.0, 0.55, 0.08, 1), (1.0, 0.86, 0.15, 1), (0.62, 0.64, 0.68, 1)
n = {'KEEP': 0, 'FREE': 0, 'CLICK': 0, 'RESHAPE': 0, 'RESHAPE_CLICK': 0, 'other': 0, 'hidden': 0, 'linked': 0, 'linked_grey': 0}
for o in D.objects:
    if o.type == 'EMPTY' and o.instance_type == 'COLLECTION':
        o.hide_render = not (SHOWL and not o.name.startswith('REF_Exterior')); continue
    if o.type not in ('MESH', 'CURVE'): continue
    if o.library is not None:
        n['linked'] += 1
        try: o.color = GREY; n['linked_grey'] += 1
        except Exception: pass
        continue
    if o.hide_render: n['hidden'] += 1; continue
    h, w = why.get(o.name, (o.get('handoff', ''), ''))
    rs = o.get('handoff_reshape', 0)
    if h == 'KEEP' and (o.name.endswith('_Click') or '_Click_' in o.name or 'click spot' in w):
        o.color = YEL if rs == 2 else CLICK; o.display_type = 'WIRE'; n['RESHAPE_CLICK' if rs == 2 else 'CLICK'] += 1
    elif rs == 1: o.color = ORANGE; n['RESHAPE'] += 1
    elif h == 'KEEP': o.color = KEEP; n['KEEP'] += 1
    elif h == 'FREE': o.color = FREE; n['FREE'] += 1
    else: o.color = (0.5, 0.5, 0.5, 1); n['other'] += 1
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_object_outline = True
sh.object_outline_color = (0.05, 0.05, 0.05); sh.show_specular_highlight = True; sh.show_backface_culling = False
sc.display.render_aa = '16'
sc.world = sc.world or D.worlds.new('W'); sc.world.color = (0.11, 0.12, 0.14)
try: sh.background_type = 'WORLD'
except Exception: pass
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.35; sc.render.film_transparent = False
cd = D.cameras.new('HC'); cam = D.objects.new('HC', cd); sc.collection.objects.link(cam); sc.camera = cam
V = {'ck_door': ((0.0, 4.72, 3.30), (0.0, 3.15, 2.70), 78, (1600, 900)),
     'ck_capt': ((0.37, 3.98, 3.06), (0.15, 3.05, 2.72), 72, (1600, 900)),
     'ck_ped': ((0.0, 4.15, 3.25), (0.0, 3.55, 2.35), 60, (1600, 900)),
     'ped_close': ((0.30, 4.02, 2.78), (0.0, 3.62, 2.28), 46, (1600, 900)),
     'ped_close_r': ((-0.30, 4.02, 2.78), (0.0, 3.62, 2.28), 46, (1600, 900)),
     'tiller': ((0.55, 4.15, 2.95), (0.80, 3.75, 2.40), 55, (1600, 900)),
     'yoke': ((0.12, 4.02, 2.92), (0.466, 3.50, 2.45), 58, (1600, 900)),
     'pedals': ((0.30, 3.40, 2.32), (0.50, 2.95, 2.10), 75, (1600, 900)),
     'pedals_in': ((0.05, 3.30, 2.25), (0.48, 2.97, 2.12), 70, (1600, 900)),
     'seat': ((-0.28, 4.80, 3.08), (0.47, 4.05, 2.42), 66, (1600, 900)),
     'seat_fwd': ((0.12, 3.55, 2.95), (0.50, 4.20, 2.45), 66, (1600, 900)),
     'plan_cut': ('ORTHO', (0.0, 11.3, 12.0), (0.0, 0.0, math.radians(90)), 18.6, 12.0 - 3.15, (3200, 620)),
     'side_cut': ('ORTHO', (-12.0, 11.3, 2.55), (math.radians(90), 0.0, math.radians(-90)), 18.6, 12.0, (3200, 640)),
     'join': ((-0.35, 6.6, 2.85), (0.15, 3.6, 2.60), 70, (1600, 900))}
log = []
for vn, v in V.items():
    if VSEL != 'all' and vn not in VSEL.split(','): continue
    if v[0] == 'ORTHO':
        _, C, R, osc, cs, res = v; cd.type = 'ORTHO'; cd.ortho_scale = osc; cd.clip_start = cs; cd.clip_end = 60
        cam.location = C; cam.rotation_euler = R
    else:
        C, T, fov, res = v; cd.type = 'PERSP'; cd.angle = math.radians(fov); cd.clip_start = 0.02; cd.clip_end = 60
        cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, '%s_%s.png' % (PFX, vn)); bpy.ops.render.render(write_still=True); log.append(vn); print('RENDERED', vn, flush=True)
json.dump({'counts': n, 'views': log, 'file': bpy.data.filepath, 'libs': [l.filepath for l in D.libraries]}, open(os.path.join(OUT, '_%s_render_log.json' % PFX), 'w'), indent=1)
print('HANDOFF_RENDER2_DONE')

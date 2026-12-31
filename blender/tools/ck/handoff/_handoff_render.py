# Review renders of the interior hand-off package: KEEP (red) vs FREE (green) - background, opens the hand-off .blend read-only,
# NOTHING SAVED.  Click spots (invisible hit boxes in the sim) are drawn as wireframes.  Workbench.
# usage: blender -b DO328JET_Interior_Handoff.blend --factory-startup --python _handoff_render.py -- <out_dir> <keep_list.json>
import bpy, sys, os, math, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, KL = a[0], a[1]; os.makedirs(OUT, exist_ok=True)
D = bpy.data; sc = bpy.context.scene; sc.frame_set(0)
why = {r['object']: (r['handoff'], (r.get('why') or '').lower()) for r in json.load(open(KL, encoding='utf-8'))}
KEEP, FREE, CLICK = (0.95, 0.20, 0.17, 1), (0.36, 0.82, 0.43, 1), (1.0, 0.62, 0.62, 1)
n = {'KEEP': 0, 'FREE': 0, 'CLICK': 0, 'other': 0, 'hidden': 0}
for o in D.objects:
    if o.type not in ('MESH', 'CURVE'):
        if o.type == 'EMPTY' and o.instance_type == 'COLLECTION': o.hide_render = True   # linked exterior reference
        continue
    if o.hide_render: n['hidden'] += 1; continue
    h, w = why.get(o.name, (o.get('handoff', ''), ''))
    if h == 'KEEP' and (o.name.endswith('_Click') or 'click' in w):
        o.color = CLICK; o.display_type = 'WIRE'; n['CLICK'] += 1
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
# perspective views: (camera, target, fov, res);  section views: ('ORTHO', location, rotation, ortho_scale, clip_start, res)
V = {'ck_door': ((0.0, 4.72, 3.30), (0.0, 3.15, 2.70), 78, (1600, 900)),
     'ck_capt': ((0.37, 3.98, 3.06), (0.15, 3.05, 2.72), 72, (1600, 900)),
     'ck_ovhd': ((-0.05, 4.05, 2.55), (0.0, 3.55, 3.85), 74, (1600, 900)),
     'ck_ped': ((0.0, 4.15, 3.25), (0.0, 3.55, 2.35), 60, (1600, 900)),
     'cab_fwd': ((0.0, 13.3, 2.98), (0.0, 4.5, 2.55), 66, (1600, 900)),
     'cab_aft': ((0.0, 5.6, 2.95), (0.0, 16.0, 2.55), 66, (1600, 900)),
     'plan_cut': ('ORTHO', (0.0, 11.3, 12.0), (0.0, 0.0, math.radians(90)), 18.6, 12.0 - 3.15, (3200, 620)),
     'side_cut': ('ORTHO', (-12.0, 11.3, 2.55), (math.radians(90), 0.0, math.radians(-90)), 18.6, 12.0, (3200, 640))}
log = []
for vn, v in V.items():
    if v[0] == 'ORTHO':
        _, C, R, osc, cs, res = v; cd.type = 'ORTHO'; cd.ortho_scale = osc; cd.clip_start = cs; cd.clip_end = 60
        cam.location = C; cam.rotation_euler = R
    else:
        C, T, fov, res = v; cd.type = 'PERSP'; cd.angle = math.radians(fov); cd.clip_start = 0.02; cd.clip_end = 60
        cam.location = C; cam.rotation_euler = (Vector(T) - Vector(C)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(OUT, 'handoff_%s.png' % vn); bpy.ops.render.render(write_still=True); log.append(vn); print('RENDERED', vn, flush=True)
json.dump({'counts': n, 'views': log, 'file': bpy.data.filepath}, open(os.path.join(OUT, '_handoff_render_log.json'), 'w'), indent=1)
print('HANDOFF_RENDER_DONE')

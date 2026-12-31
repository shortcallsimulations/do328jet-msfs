# Hand-off package v2 (2026-11-12, the author): (1) the EFB tablets and mounts leave the package - they stay in the master file;
# (2) the tiller, both power levers (G/A buttons, cut-off latches), the flap lever, the parking-brake handle and the four crew-seat
# armrests are marked "KEEP - remodel allowed" (custom prop handoff_reshape = 1, object colour  [yokes / columns and rudder pedals
# were in the list for an hour; the author compared them with photos and they stay as is]
# orange); their click spots get handoff_reshape = 2 (may be resized to the new handle).  Writes the updated keep list next to the file.
# usage: blender -b DO328JET_Interior_Handoff.blend --factory-startup --python _handoff_v2.py -- <keep_list.json> <out_dir> <save 0|1>
import bpy, sys, json, os, csv
a = sys.argv[sys.argv.index('--') + 1:]; KL, OUT, SAVE = a[0], a[1], a[2] == '1'
D = bpy.data; R = {'deleted': [], 'reshape': [], 'reshape_click': [], 'problems': []}
EFB = ['CKPT_EFB_L', 'CKPT_EFB_R', 'CKPT_EFB_L_Screen', 'CKPT_EFB_R_Screen', 'CKPT_EFB_Stow_Click_L', 'CKPT_EFB_Stow_Click_R', 'CKPT_EFBMount_L', 'CKPT_EFBMount_R']
RESHAPE = ['CKPT_Tiller', 'CKPT_Tiller_Knob',
           'CKPT_PED_PWR_L', 'CKPT_PED_PWR_R', 'CKPT_PED_PWR_L_TOGA', 'CKPT_PED_PWR_R_TOGA', 'CKPT_PED_PWR_L_LATCH', 'CKPT_PED_PWR_R_LATCH',
           'CKPT_PED_FLAP', 'CKPT_PED_PBRAKE',
           'CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatArm_R_In', 'CKPT_SeatArm_R_Out']
# 1 EFB out: anything else parented to them would be orphaned -> refuse
for n in EFB:
    o = D.objects.get(n)
    if o is None: R['problems'].append('missing ' + n); continue
    for c in o.children:
        if c.name not in EFB: R['problems'].append('%s has child %s' % (n, c.name))
if not R['problems']:
    for n in EFB:
        o = D.objects[n]; me = o.data; D.objects.remove(o, do_unlink=True); R['deleted'].append(n)
        if me is not None and getattr(me, 'users', 1) == 0: D.meshes.remove(me)
    c = D.collections.get('INT_EFB')
    if c is not None and len(c.all_objects) == 0:
        D.collections.remove(c); R['deleted'].append('collection INT_EFB')
# 2 remodel-allowed parts
ORANGE, PINK = (1.0, 0.55, 0.08, 1.0), (1.0, 0.62, 0.62, 1.0)
for n in RESHAPE:
    o = D.objects.get(n)
    if o is None: R['problems'].append('missing ' + n); continue
    o['handoff_reshape'] = 1; o.color = ORANGE; R['reshape'].append(n)
for o in D.objects:
    if o.library or not o.name.endswith('_Click') and '_Click_' not in o.name: continue
    p = o.parent.name if o.parent else ''
    if p in RESHAPE or any(o.name.startswith(k) for k in ('CKPT_PED_PWR_', 'CKPT_PED_FLAP', 'CKPT_PED_PBRAKE', 'CKPT_Tiller', 'CKPT_SeatArm_')):
        o['handoff_reshape'] = 2; R['reshape_click'].append(o.name)
# README
t = D.texts.get('HANDOFF_README')
if t and 'REMODEL ALLOWED' not in t.as_string():
    t.write('\n\nv2 (2026-11-12)\n- The EFB tablets and their mounts are not part of the package; they stay in the master file. Leave the space around the\n'
            '  mount points (both side consoles, at the window sills) clear.\n'
            '- KEEP - REMODEL ALLOWED (orange, custom prop handoff_reshape = 1): the tiller, both power levers (G/A buttons, cut-off\n'
            '  latches), the flap lever, the parking-brake handle and the four crew-seat armrests (CKPT_SeatArm_*). The yokes, control\n'
            '  columns and rudder pedals stay as they are. The crew seats themselves, their sheepskin covers and seat tracks are FREE.\n'
            '  Rebuild their meshes as you like, but keep each object, its name, origin, rotation, parent and custom properties (they\n'
            '  hold the animation): edit the mesh or swap the mesh data, never apply transforms or move the origin. Their click spots\n'
            '  (handoff_reshape = 2) may be resized or moved to the new handle; keep their names and parents. See the spec for travel.\n')
# keep list v2
rows = [r for r in json.load(open(KL, encoding='utf-8')) if r['object'] not in EFB]
for r in rows:
    r['reshape'] = 'remodel allowed' if r['object'] in RESHAPE else ('click area may be resized' if r['object'] in R['reshape_click'] else '')
json.dump(rows, open(os.path.join(OUT, 'handoff_keep_list_v2.json'), 'w', encoding='utf-8'), indent=1)
with open(os.path.join(OUT, 'handoff_keep_list_v2.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); keys = list(rows[0].keys()); w.writerow(keys)
    for r in rows: w.writerow([r[k] if not isinstance(r[k], list) else ' '.join('%.4f' % v for v in r[k]) for k in keys])
R['n_rows'] = len(rows); R['n_keep'] = sum(r['handoff'] == 'KEEP' for r in rows); R['n_free'] = sum(r['handoff'] == 'FREE' for r in rows)
R['n_objects_local_mesh'] = sum(1 for o in D.objects if o.library is None and o.type == 'MESH')
if SAVE and not R['problems']: bpy.ops.wm.save_mainfile()
R['saved'] = SAVE and not R['problems']
json.dump(R, open(os.path.join(OUT, '_handoff_v2_result.json'), 'w'), indent=1); print('HANDOFF_V2_DONE', R['problems'])

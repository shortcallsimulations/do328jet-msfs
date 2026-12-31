
"""sw5 review prep (read-only on its input): show/hide objects for review renders, save a copy.  NOT for main.
usage: blender -b <in.blend> --factory-startup --python sw5_prep.py -- <out.blend> <mode>
mode: 'before' = un-hide the v1.51b side framing (wall, door, access cover, moulding, forward liner) against the new panel; 'asis' = leave."""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE = a[0], a[1]
D = bpy.data
SHOW = ['CKPT_StowWall_%s', 'CKPT_StowDoor_%s', 'CKPT_AccessCover_%s', 'CKPT_AccessCoverScrews_%s', 'CKPT_Liner_SideFwd_%s']
if MODE == 'before':
    for s in 'LR':
        for n in SHOW:
            o = D.objects.get(n % s)
            if o: o.hide_render = False; o.hide_viewport = False
    o = D.objects.get('CKPT_WinMould')
    if o: o.hide_render = False; o.hide_viewport = False
HIDE = ['CKPT_EFBMount_L', 'CKPT_EFBMount_R', 'CKPT_EFB_L', 'CKPT_EFB_L_Screen', 'CKPT_EFB_R', 'CKPT_EFB_R_Screen', 'CKPT_EFB_Stow_Click_L', 'CKPT_EFB_Stow_Click_R',
        'CKPT_Yoke_L', 'CKPT_Yoke_R', 'CKPT_Column_L', 'CKPT_Column_R', 'CKPT_ColumnBoot_L', 'CKPT_ColumnBoot_R']
n = 0
for nm in HIDE:
    o = D.objects.get(nm)
    if o: o.hide_render = True; n += 1
for o in D.objects:
    if o.name.startswith(('CKPT_Seat_', 'CKPT_SeatArm_', 'CKPT_SeatFleece_', 'CKPT_SeatBelt', 'CKPT_Harness')): o.hide_render = True; n += 1
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SW5_PREP ok', MODE, 'hidden', n)

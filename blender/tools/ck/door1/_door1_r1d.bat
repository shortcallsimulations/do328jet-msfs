@echo off
if not exist D:\do328_work\door1 mkdir D:\do328_work\door1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\cab5\cab5_r1b.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\door1\fix_flipstep_r1d.py -- save D:\do328_work\door1\door1_r1d.blend D:\do328_work\door1\door1_r1d.json > D:\do328_work\door1\log_door1_r1d.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\door1\door1_r1d.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5d.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\door1\rend1d r1d C:\dev\do328jet\blender\tools\ck\door1\views_door1.json ent21_left,door_in_close own_int_cablong_cablight_simamb > D:\do328_work\door1\log_r_r1d_in.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\door1\door1_r1d.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5d.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\door1\rend1d r1d C:\dev\do328jet\blender\tools\ck\door1\views_door1.json door_out_open own_int_simamb_f100 > D:\do328_work\door1\log_r_r1d_out.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\door1\door1_r1d.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5d.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\door1\rend1d\seq r1d C:\dev\do328jet\blender\tools\ck\door1\views_door1.json door_out_flip own_int_simamb_anim84-100-1 > D:\do328_work\door1\log_r_r1d_seq.txt 2>&1

echo DONE > D:\do328_work\door1\door1_r1d.done

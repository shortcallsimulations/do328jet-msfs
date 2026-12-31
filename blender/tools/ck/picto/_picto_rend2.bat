@echo off

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\picto\picto_r1.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\picto\rend2 r1b C:\dev\do328jet\blender\tools\ck\picto\views_picto.json picto_aft,picto_fwd own_int_cablong_cablight_simamb > D:\do328_work\picto\log_r_r1b.txt 2>&1

echo DONE > D:\do328_work\picto\picto_rend2.done

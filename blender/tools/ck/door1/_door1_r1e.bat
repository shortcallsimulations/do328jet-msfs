@echo off

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\door1\door1_r1d.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\door1\fix_hatchL_cover_r1.py -- save D:\do328_work\door1\door1_r1e.blend D:\do328_work\door1\door1_r1e.json > D:\do328_work\door1\log_door1_r1e.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\door1\door1_r1e.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5d.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\door1\rend1e r1e C:\dev\do328jet\blender\tools\ck\cab5\views_cab5.json aft19_left,exitL_close,exitR_close own_int_cablong_cablight_simamb > D:\do328_work\door1\log_r_r1e_in.txt 2>&1

echo DONE > D:\do328_work\door1\door1_r1e.done

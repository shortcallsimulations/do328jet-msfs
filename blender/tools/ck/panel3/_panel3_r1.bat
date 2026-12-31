@echo off
if not exist D:\do328_work\panel3 mkdir D:\do328_work\panel3

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\panel3\panel3_build_r1.py -- save D:\do328_work\panel3\panel3_r1.blend D:\do328_work\panel3\panel3_r1.json > D:\do328_work\panel3\log_panel3_r1.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5e.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\panel3\rend1 now C:\dev\do328jet\blender\tools\ck\panel3\views_panel3.json all own_int_simamb > D:\do328_work\panel3\log_r_now.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\panel3\panel3_r1.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5e.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\panel3\rend1 r1 C:\dev\do328jet\blender\tools\ck\panel3\views_panel3.json all own_int_simamb > D:\do328_work\panel3\log_r_r1.txt 2>&1

echo DONE > D:\do328_work\panel3\panel3_r1.done

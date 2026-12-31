@echo off

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\panel3\panel3_build_r2.py -- save D:\do328_work\panel3\panel3_r2.blend D:\do328_work\panel3\panel3_r2.json > D:\do328_work\panel3\log_panel3_r2.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\panel3\panel3_r2.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\panel3\rend3 r2 C:\dev\do328jet\blender\tools\ck\panel3\views_panel3.json corner_lh,corner_rh,ck_front,front_ortho_like own_int_simamb > D:\do328_work\panel3\log_r3_r2.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\panel3\rend3 now C:\dev\do328jet\blender\tools\ck\panel3\views_panel3.json front_ortho_like own_int_simamb > D:\do328_work\panel3\log_r3_now.txt 2>&1

echo DONE > D:\do328_work\panel3\panel3_r2.done

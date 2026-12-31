@echo off

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\binfwd\binfwd_r2.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\binfwd\fix_binfwd_trim_r1.py -- save D:\do328_work\binfwd\binfwd_r3.blend D:\do328_work\binfwd\binfwd_r3.json > D:\do328_work\binfwd\log_binfwd_r3.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\binfwd\binfwd_r3.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\binfwd\rend3 r3 C:\dev\do328jet\blender\tools\ck\binfwd\views_binfwd.json ent21_right,binfwd_under,binfwd_aisle own_int_cablong_cablight_simamb > D:\do328_work\binfwd\log_r_r3.txt 2>&1

echo DONE > D:\do328_work\binfwd\binfwd_r3.done

@echo off
if not exist D:\do328_work\binfwd mkdir D:\do328_work\binfwd

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\binfwd\build_binfwd_r2.py -- save D:\do328_work\binfwd\binfwd_r2.blend D:\do328_work\binfwd\binfwd_r2.json > D:\do328_work\binfwd\log_binfwd_r2.txt 2>&1


"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\binfwd\binfwd_r2.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5d.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\binfwd\rend1 r2 C:\dev\do328jet\blender\tools\ck\binfwd\views_binfwd.json all own_int_cablong_cablight_simamb > D:\do328_work\binfwd\log_r_r2.txt 2>&1

echo DONE > D:\do328_work\binfwd\binfwd_r2.done

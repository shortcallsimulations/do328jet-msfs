@echo off
if not exist D:\do328_work\picto mkdir D:\do328_work\picto

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\picto\picto_build_r1.py -- save D:\do328_work\picto\picto_r1.blend D:\do328_work\picto\picto_r1.json C:\dev\do328jet\blender\tex\DO328_CAB_PICTO_ALBD.PNG > D:\do328_work\picto\log_picto_r1.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\picto\rend1 now C:\dev\do328jet\blender\tools\ck\picto\views_picto.json all own_int_cablong_cablight_simamb > D:\do328_work\picto\log_r_now.txt 2>&1

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b D:\do328_work\picto\picto_r1.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps C:\dev\do328jet\_stage\picto\rend1 r1 C:\dev\do328jet\blender\tools\ck\picto\views_picto.json all own_int_cablong_cablight_simamb > D:\do328_work\picto\log_r_r1.txt 2>&1

echo DONE > D:\do328_work\picto\picto_r1.done

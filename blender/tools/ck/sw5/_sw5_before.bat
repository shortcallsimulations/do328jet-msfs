@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sw5
set S=C:\dev\do328jet\_stage\sw5\rend0
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\sw5\sw5_prep.py -- %W%\before.blend before > %W%\log_prep_before.txt 2>&1
%BL% -b %W%\before.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% before %CK%\sw5\views_sw5.json eye_lh,pz_lh,pz_rh,corner_lh,side_lh,blue_photo,close_lh,close_rh,low_lh own_int_simamb > %W%\log_r_before.txt 2>&1
echo DONE > %W%\before.done
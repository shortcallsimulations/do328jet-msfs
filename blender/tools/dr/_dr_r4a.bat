@echo off
rem r4a: FSB r3 candidate from main + close-up renders (main and r4a).  Review copy only.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v187\r4a
if not exist %S% mkdir %S%
if exist %S%\r4a.done del %S%\r4a.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\dr_build4.py -- %T%\fsb_r2.json %T%\fsb_r3.json D:\do328_work\dr1\dr_r4a.blend %S%\build4_report.json > %S%\log_build4.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\fsb_views.py -- %S% main > %S%\log_views_main.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r4a.blend --python %T%\fsb_views.py -- %S% r4a > %S%\log_views_r4a.txt 2>&1
echo DONE > %S%\r4a.done

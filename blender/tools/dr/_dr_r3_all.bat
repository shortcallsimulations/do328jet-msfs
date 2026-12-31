@echo off
rem r3 final: build dr_r3.blend (open rails from the photo match, swap at 93) + review renders on r3 (read-only on main)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v186d\r3
if exist %S%\r3all.done del %S%\r3all.done
%BL% -b D:\do328_work\dr1\dr_r2.blend --python %T%\dr_build3.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %S%\r3_parts.json D:\do328_work\dr1\dr_r3.blend %S%\build3_report.json --swap 93 > %S%\log_build3.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r3.blend --python %T%\dr_views3.py -- %S%\views r3 > %S%\log_views_r3.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r3.blend --python %T%\pm_render.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam2.json %S%\pm > %S%\log_pm_r3.txt 2>&1
echo DONE > %S%\r3all.done

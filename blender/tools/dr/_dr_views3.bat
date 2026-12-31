@echo off
rem r3 review renders: r2 vs r3 views + photo-match camera on r3 (read-only)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v186d\r3
if exist %S%\views3.done del %S%\views3.done
%BL% -b D:\do328_work\dr1\dr_r2.blend --python %T%\dr_views3.py -- %S%\views r2 > %S%\log_views_r2.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r3.blend --python %T%\dr_views3.py -- %S%\views r3 > %S%\log_views_r3.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r3.blend --python %T%\pm_render.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam2.json %S%\pm > %S%\log_pm_r3.txt 2>&1
echo DONE > %S%\views3.done

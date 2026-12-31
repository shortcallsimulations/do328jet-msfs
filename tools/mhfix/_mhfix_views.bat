@echo off
rem mesh-health fix evidence renders (background, read only): _mhfix_views.bat <blend> <views.json> <out dir> <tag>
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if not exist %3 mkdir %3
del %3\views_%4.done 2>nul
%BL% -b %1 --python C:\dev\do328jet\tools\mh\mh_views.py -- %2 %3 > %3\log_views_%4.txt 2>&1
echo DONE > %3\views_%4.done

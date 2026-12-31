@echo off
rem mesh-health fixes P1 (background on the main, saves a review copy; the main is never saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\mhfix
if not exist %O% mkdir %O%
del %O%\p1.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\mhfix\mhfix_p1.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %O%\mh_p1.blend > %O%\log_p1.txt 2>&1
echo DONE > %O%\p1.done

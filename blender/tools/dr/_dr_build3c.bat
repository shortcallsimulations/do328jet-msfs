@echo off
rem DO328JET door-area r3 candidate (open-pose rails from the photo match) - review copy only, main never saved.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v186d\r3
if exist %S%\build3.done del %S%\build3.done
%BL% -b D:\do328_work\dr1\dr_r2.blend --python %T%\dr_build3.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %S%\r3_parts.json D:\do328_work\dr1\dr_r3.blend %S%\build3_report.json --swap 93 > %S%\log_build3.txt 2>&1
echo DONE > %S%\build3.done

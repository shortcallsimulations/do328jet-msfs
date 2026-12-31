@echo off
rem exterior photo-match audit r2: renders + boundary 3D points of the main from solved photo cameras (background, read only)
rem   _pa_render2.bat <cams.json> <out dir> <tag>
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\pa
if not exist %O% mkdir %O%
del %O%\render_%3.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\pa\pa_render.py -- %1 %2 > %O%\log_render_%3.txt 2>&1
echo DONE > %O%\render_%3.done

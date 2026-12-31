@echo off
rem exterior photo-match audit: renders of the main from the solved photo cameras (background, read only)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\pa
if not exist %O% mkdir %O%
del %O%\render.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\pa\pa_render.py -- C:\dev\do328jet\tools\pa\cams.json C:\dev\do328jet\_stage\pa\r1 > %O%\log_render.txt 2>&1
echo DONE > %O%\render.done

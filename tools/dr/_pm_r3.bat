@echo off
rem Door photo match r3 (2026-11-21, the author "show me a photo match of the open door"): current main, solved camera of the v1.86 match.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set O=C:\dev\do328jet\_stage\pmdoor\r3
if not exist %O% mkdir %O%
del %O%\pm.done 2>nul
%BL% -b %MAIN% --python C:\dev\do328jet\tools\dr\pm_render_r3.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %O% > %O%\log_render.txt 2>&1
echo DONE > %O%\pm.done

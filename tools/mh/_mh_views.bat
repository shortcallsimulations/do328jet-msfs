@echo off
rem mesh health sweep evidence renders (background, read only)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\mh\views
if not exist %O% mkdir %O%
del %O%\views.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\mh\mh_views.py -- C:\dev\do328jet\tools\mh\views.json %O% > %O%\log_views.txt 2>&1
echo DONE > %O%\views.done

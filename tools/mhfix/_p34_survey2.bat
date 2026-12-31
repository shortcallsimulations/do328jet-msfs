@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\mhfix\survey2
if not exist %O% mkdir %O%
del %O%\survey.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\mhfix\p34_survey.py -- C:\dev\do328jet\tools\mhfix\views_survey2.json %O% > %O%\log_survey.txt 2>&1
echo DONE > %O%\survey.done

@echo off
rem GEAR_BAYS + ENGINE UV layout r4 (review copy; main untouched)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\gbe
if not exist %O% mkdir %O%
if exist %O%\_r4.done del %O%\_r4.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\gbe\gbe_uv_build.py -- %O%\gbe_review_r4.blend C:\dev\do328jet\_stage\gbe\rend_r4 > %O%\_r4_log.txt 2>&1
echo DONE > %O%\_r4.done

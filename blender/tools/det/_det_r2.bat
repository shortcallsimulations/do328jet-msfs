@echo off
rem DETAILS UV layout r2 (review copy; main untouched)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\det
if not exist %O% mkdir %O%
if exist %O%\_r2.done del %O%\_r2.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\det\det_uv_build.py -- %O%\det_review_r2.blend C:\dev\do328jet\_stage\det\rend_r2 > %O%\_r2_log.txt 2>&1
echo DONE > %O%\_r2.done

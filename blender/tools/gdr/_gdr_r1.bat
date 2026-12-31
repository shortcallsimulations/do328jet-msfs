@echo off
rem GEAR_DOORS UV layout r1 (review copy; main untouched)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\gdr
if not exist %O% mkdir %O%
if exist %O%\_r1.done del %O%\_r1.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\gdr\gdr_uv_build.py -- %O%\gdr_review_r1.blend C:\dev\do328jet\_stage\gdr\rend_r1 > %O%\_r1_log.txt 2>&1
echo DONE > %O%\_r1.done

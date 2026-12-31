@echo off
rem FUSELAGE stretched wall UVs fix r1 -> review copy (main untouched)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\fusuv
if not exist %O% mkdir %O%
if exist %O%\_r1.done del %O%\_r1.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\fusuv\fus_uvfix_r1.py -- %O%\fusuv_r1.blend > %O%\_r1_log.txt 2>&1
echo DONE > %O%\_r1.done

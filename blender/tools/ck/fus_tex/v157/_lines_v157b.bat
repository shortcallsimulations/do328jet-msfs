@echo off
rem v1.57b nose-line review renders: before (deployed v1.57 maps) / after (NORM v157b), same glTF
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\ck\fus_tex\v157
set O=C:\dev\do328jet\_stage\v157b\rend
if not exist %O% mkdir %O%
if exist %O%\render.done del %O%\render.done
%BL% -b --factory-startup --python %V%\_lines_view_v157b.py -- D:\do328_work\gd_view\v157b_def\model\DO328JET_Exterior.gltf %O% after all 100 > %O%\log_after.txt 2>&1
%BL% -b --factory-startup --python %V%\_lines_view_v157b.py -- D:\do328_work\gd_view\v157_def\model\DO328JET_Exterior.gltf %O% before all 100 > %O%\log_before.txt 2>&1
echo DONE > %O%\render.done

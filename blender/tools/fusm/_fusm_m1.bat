@echo off
rem FUSELAGE Painter master m1: low-poly FUS mesh from the CURRENT main (v1.59 edge-UV fix, v1.64 doors; gear doors closed), background, nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\ck\fus_tex\v157
set O=D:\do328_work\fusm\m1
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
if not exist %O% mkdir %O%
if exist %O%\_m1.done del %O%\_m1.done
%BL% -b %M% --python %V%\_fus157_dump_fbx.py -- %O% %V%\door_closed_xf.json > %O%\_dump_log.txt 2>&1
echo DONE > %O%\_m1.done

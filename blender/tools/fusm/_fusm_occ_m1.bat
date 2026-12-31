@echo off
rem FUSELAGE Painter master m1: occluder scene from the CURRENT main (gear doors closed, no reg plates), background, nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\ck\fus_tex\v157
set O=D:\do328_work\fusm\m1
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
if exist %O%\_occ.done del %O%\_occ.done
%BL% -b %M% --python C:\dev\do328jet\blender\tools\fusm\_ext_occluders_fbx_m1.py -- %O%\EXT_OCCLUDERS_m1.fbx %V%\door_closed_xf.json > %O%\_occ_log.txt 2>&1
echo DONE > %O%\_occ.done

@echo off
rem v1.57 Painter catch-up r2: low-poly FUSELAGE_v157.fbx (gear doors closed) + occluders EXT_OCCLUDERS_v157.fbx, background on main, nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\ck\fus_tex\v157
set O=D:\do328_work\fus157\r2
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
if not exist %O% mkdir %O%
if exist %O%\_r2.done del %O%\_r2.done
%BL% -b %M% --python %V%\_fus157_dump_fbx.py -- %O% %V%\door_closed_xf.json > %O%\_dump_log.txt 2>&1
%BL% -b %M% --python %V%\_ext_occluders_fbx_v157.py -- %O%\EXT_OCCLUDERS_v157.fbx %V%\door_closed_xf.json > %O%\_occ_log.txt 2>&1
echo DONE > %O%\_r2.done

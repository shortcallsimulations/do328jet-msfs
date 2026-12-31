@echo off
rem v1.57 Painter catch-up: FUSELAGE dump + Painter FBX (textured faces only) from the main file, background, nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\fus157
if not exist %O% mkdir %O%
if exist %O%\_dump.done del %O%\_dump.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\ck\fus_tex\v157\_fus157_dump_fbx.py -- %O% > %O%\_dump_log.txt 2>&1
echo DONE > %O%\_dump.done

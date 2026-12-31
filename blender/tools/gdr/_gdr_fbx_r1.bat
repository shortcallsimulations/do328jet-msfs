@echo off
rem GEAR_DOORS Painter mesh + occluders + cloud dump from the gdr review copy r1 (nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\gdr\paint_r1
if not exist %O% mkdir %O%
if exist %O%\_fbx.done del %O%\_fbx.done
%BL% -b D:\do328_work\gdr\gdr_review_r1.blend --python C:\dev\do328jet\blender\tools\gdr\_gdr_painter_fbx.py -- %O% GEAR_DOORS > %O%\_gdr_log.txt 2>&1
echo DONE > %O%\_fbx.done

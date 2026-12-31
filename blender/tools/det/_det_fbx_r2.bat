@echo off
rem DETAILS Painter mesh + occluders + cloud dump from the det review copy r2 (nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\gbe
set O=D:\do328_work\det\paint_r2
if not exist %O% mkdir %O%
if exist %O%\_fbx.done del %O%\_fbx.done
%BL% -b D:\do328_work\det\det_review_r2.blend --python %V%\_set_painter_fbx.py -- %O% DETAILS > %O%\_det_log.txt 2>&1
echo DONE > %O%\_fbx.done

@echo off
rem GEAR_BAYS / ENGINE Painter meshes + occluders + cloud dumps from the gbe review copy r5 (nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set V=C:\dev\do328jet\blender\tools\gbe
set O=D:\do328_work\gbe\paint_r5
if not exist %O% mkdir %O%
if exist %O%\_fbx.done del %O%\_fbx.done
%BL% -b D:\do328_work\gbe\gbe_review_r5.blend --python %V%\_set_painter_fbx.py -- %O% GEAR_BAYS > %O%\_gb_log.txt 2>&1
%BL% -b D:\do328_work\gbe\gbe_review_r5.blend --python %V%\_set_painter_fbx.py -- %O% ENGINE > %O%\_en_log.txt 2>&1
echo DONE > %O%\_fbx.done

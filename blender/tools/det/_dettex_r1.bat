@echo off
rem DETAILS texture review renders r1 (review copy; nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\det\tex_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b D:\do328_work\det\det_review_r2.blend --python C:\dev\do328jet\blender\tools\det\det_tex_view.py -- C:\dev\do328jet\_stage\det\final_r1 %O% all 100 > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

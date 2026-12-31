@echo off
rem GEAR_BAYS + ENGINE texture review renders r3 (review copy; nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\gbe\tex_r3
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b D:\do328_work\gbe\gbe_review_r6.blend --python C:\dev\do328jet\blender\tools\gbe\gbe_tex_view.py -- C:\dev\do328jet\_stage\gbe\final_r2 %O% all 100 > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

@echo off
rem DETAILS texture review renders r3 (review copy; nothing saved): pitot views, 'after' with final_r3
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\det\tex_r3
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b D:\do328_work\det\det_review_r2.blend --python C:\dev\do328jet\blender\tools\det\det_tex_view.py -- C:\dev\do328jet\_stage\det\final_r3 %O% pitot_lh,stby_aoa_lh 100 after > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

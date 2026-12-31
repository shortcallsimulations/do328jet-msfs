@echo off
rem FUSELAGE wall UV fix r1: UV dumps (main = before, review = after) + Memphis-livery renders; nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\fusuv
set A=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture.MEMPHIS\DO328_FUS_ALBD.PNG
set O=C:\dev\do328jet\_stage\fusuv\view_r1b
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\_fusuv_dump.py -- %O%\uv_before.json - > %O%\_log_d1.txt 2>&1
%BL% -b D:\do328_work\fusuv\fusuv_r1.blend --python %T%\_fusuv_dump.py -- %O%\uv_after.json %O%\uv_before.json > %O%\_log_d2.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\_fusuv_view.py -- %A% %O% mem_before > %O%\_log_b.txt 2>&1
%BL% -b D:\do328_work\fusuv\fusuv_r1.blend --python %T%\_fusuv_view.py -- %A% %O% mem_after > %O%\_log_a.txt 2>&1
echo DONE > %O%\_done.txt

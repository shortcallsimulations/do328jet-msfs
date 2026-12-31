@echo off
rem FUSELAGE wall UV fix review renders: before (main) / after (fusuv_r1 review copy); nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set S=C:\dev\do328jet\blender\tools\fusuv\_fusuv_view.py
set A=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
set O=C:\dev\do328jet\_stage\fusuv\view_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %S% -- %A% %O% before > %O%\_log_b.txt 2>&1
%BL% -b D:\do328_work\fusuv\fusuv_r1.blend --python %S% -- %A% %O% after > %O%\_log_a.txt 2>&1
echo DONE > %O%\_done.txt

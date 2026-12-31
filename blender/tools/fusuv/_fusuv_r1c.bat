@echo off
rem FUSELAGE wall UV fix r1c: rebuild the review copy, then UV dump + Memphis / default renders of the AFTER state; nothing saved to main
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\fusuv
set W=D:\do328_work\fusuv
set AM=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture.MEMPHIS\DO328_FUS_ALBD.PNG
set AD=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
set O=C:\dev\do328jet\_stage\fusuv\view_r1c
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
if exist %W%\fusuv_r1.blend.json del %W%\fusuv_r1.blend.json
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\fus_uvfix_r1.py -- %W%\fusuv_r1.blend > %W%\_r1c_log.txt 2>&1
%BL% -b %W%\fusuv_r1.blend --python %T%\_fusuv_dump.py -- %O%\uv_after.json C:\dev\do328jet\_stage\fusuv\view_r1b\uv_before.json > %O%\_log_d2.txt 2>&1
%BL% -b %W%\fusuv_r1.blend --python %T%\_fusuv_view.py -- %AM% %O% mem_after > %O%\_log_a.txt 2>&1
%BL% -b %W%\fusuv_r1.blend --python %T%\_fusuv_view.py -- %AD% %O% after > %O%\_log_a2.txt 2>&1
echo DONE > %O%\_done.txt

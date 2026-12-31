@echo off
rem Exterior registration r1: review renders of D:\do328_work\reg1\reg_r1.blend (default + ASXGS preview / Memphis N328SC, plates hidden); nothing saved
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\reg
set AD=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
set AM=C:\dev\do328jet\_stage\reg1\mem\DO328_FUS_ALBD.PNG
set O=C:\dev\do328jet\_stage\reg1\view_r2
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b D:\do328_work\reg1\reg_r1.blend --python %T%\_reg_view2.py -- %AD% %T%\reg_text_ASXGS.png %T%\reg_views_r2.json %O% def > %O%\_log_def.txt 2>&1
%BL% -b D:\do328_work\reg1\reg_r1.blend --python %T%\_reg_view2.py -- %AM% none %T%\reg_views_r2.json %O% mem > %O%\_log_mem.txt 2>&1
echo DONE > %O%\_done.txt

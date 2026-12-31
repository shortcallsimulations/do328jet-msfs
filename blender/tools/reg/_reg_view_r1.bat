@echo off
rem Exterior registration placement review r1: background on the main (read-only, nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\reg
set A=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
set O=C:\dev\do328jet\_stage\reg1\view_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\_reg_view.py -- %A% %T%\reg_text_ASXGS.png %T%\reg_plates_r1.json %O% > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set AC=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet
set O=C:\dev\do328jet\_stage\doorfix\view_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\livery\doorfix\_doorfix_view.py -- %AC%\texture.MEMPHIS\DO328_FUS_ALBD.PNG C:\dev\do328jet\_stage\doorfix\r1\DO328_FUS_ALBD.PNG %AC%\texture\DO328_FUS_COMP.PNG %O% 100 > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

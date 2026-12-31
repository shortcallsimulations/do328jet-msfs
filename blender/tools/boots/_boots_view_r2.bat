@echo off
rem De-ice boot texture r2 (black): review renders on the main (read-only, nothing saved). before = package maps, after = _stage\boots\out_r2
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\boots
set BEF=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set AFT=C:\dev\do328jet\_stage\boots\out_r2
set O=C:\dev\do328jet\_stage\boots\view_r2
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\_boots_view.py -- %BEF% %AFT% %T%\boots_views_r2.json %O% > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

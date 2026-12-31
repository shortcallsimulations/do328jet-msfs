@echo off
rem WINGS / TAIL / NACELLES panel-line normals r1: review renders on the main (read-only, nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\wtnn
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture
set NR=C:\dev\do328jet\_stage\wtnn\norm_r1
set O=C:\dev\do328jet\_stage\wtnn\view_r1
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\_wtnn_view.py -- %TEX% %NR% %T%\wtnn_views_r1.json %O% > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

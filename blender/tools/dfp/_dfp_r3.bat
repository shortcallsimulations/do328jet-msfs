@echo off
rem dorsal fin + pylon aft fairing shape review r3 (main read-only, nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=C:\dev\do328jet\_stage\dfp\r3
if not exist %O% mkdir %O%
if exist %O%\_done.txt del %O%\_done.txt
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\dfp\_dfp_view.py -- C:\dev\do328jet\blender\tools\dfp\dfp_views_r3.json %O% all > %O%\_log.txt 2>&1
echo DONE > %O%\_done.txt

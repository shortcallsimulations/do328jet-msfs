@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set O=D:\do328_work\cab_b1r2
if not exist %O% mkdir %O%
del %O%\b1.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\b1_build.py -- %O%\DO328JET_Exterior_cabB1r2.blend %O%\b1_build_log.json > %O%\log_build.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB1r2.blend --python %T%\cab_views.py -- %T%\views_b1.json %O%\after > %O%\log_after.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB1r2.blend --python %T%\cab_cube.py -- %O%\aft19 0.26 12.51 2.92 1.0 0 0 1024 013 > %O%\log_cube.txt 2>&1
echo DONE > %O%\b1.done

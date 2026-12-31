@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set O=D:\do328_work\cab_b3
del %O%\b3c.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\b3_build.py -- %O%\DO328JET_Exterior_cabB3.blend %O%\b3_build_log.json > %O%\log_build.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB3.blend --python %T%\cab_views.py -- %T%\views_b3.json %O%\after > %O%\log_after.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\cab_views.py -- %T%\views_b4s.json D:\do328_work\cab_b4\cur > %O%\log_b4s.txt 2>&1
echo DONE > %O%\b3c.done

@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set O=D:\do328_work\cab_b4
del %O%\b4v.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\cab_views.py -- %T%\views_b4.json %O%\before > %O%\log_before.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB4.blend --python %T%\cab_views.py -- %T%\views_b4.json %O%\after > %O%\log_after.txt 2>&1
echo DONE > %O%\b4v.done

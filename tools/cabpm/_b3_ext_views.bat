@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set O=D:\do328_work\cab_b3m2
del %O%\b3x.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\cab_views.py -- %T%\views_b3x.json %O%\xbefore > %O%\log_xbefore.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB3.blend --python %T%\cab_views.py -- %T%\views_b3x.json %O%\xafter > %O%\log_xafter.txt 2>&1
echo DONE > %O%\b3x.done

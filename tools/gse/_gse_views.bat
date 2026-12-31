@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\gse
set O=D:\do328_work\gse
del %O%\views.done 2>nul
%BL% -b %O%\DO328JET_Exterior_gse.blend --python %T%\gse_views.py -- %T%\views_gse.json %O%\r1 > %O%\log_views.txt 2>&1
echo DONE > %O%\views.done

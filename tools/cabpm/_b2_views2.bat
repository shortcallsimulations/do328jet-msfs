@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\cabpm
set O=D:\do328_work\cab_b2
del %O%\b2v2.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\cab_views.py -- %T%\views_b2b.json %O%\before2 > %O%\log_before2.txt 2>&1
%BL% -b %O%\DO328JET_Exterior_cabB2.blend --python %T%\cab_views.py -- %T%\views_b2b.json %O%\after2 > %O%\log_after2.txt 2>&1
echo DONE > %O%\b2v2.done

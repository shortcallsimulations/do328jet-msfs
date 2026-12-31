@echo off
rem r7: re-render the top-step view (wider) for r7 (after) and r6 (before).
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set C=D:\do328_work\doorrig
set R=C:\dev\do328jet\_stage\doorrig\r7
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
del %R%\r7c.done 2>nul
%BL% -b %C%\DO328JET_Exterior_doorrig_r7.blend --python %T%\dg_views.py -- %T%\views_r7c.json %R%\rv open after %TEX% > %R%\log_vc_after.txt 2>&1
%BL% -b %C%\DO328JET_Exterior_doorrig_r6.blend --python %T%\dg_views.py -- %T%\views_r7c.json %R%\rv open before %TEX% > %R%\log_vc_before.txt 2>&1
echo DONE > %R%\r7c.done

@echo off
rem r7: re-render three views with fixed cameras (overhead, floor at the pins) for r7 (after) and r6 (before).
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set C=D:\do328_work\doorrig
set R=C:\dev\do328jet\_stage\doorrig\r7
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
del %R%\r7v.done 2>nul
for %%M in (open closed) do %BL% -b %C%\DO328JET_Exterior_doorrig_r7.blend --python %T%\dg_views.py -- %T%\views_r7b.json %R%\rv %%M after %TEX% > %R%\log_vb_after_%%M.txt 2>&1
for %%M in (open closed) do %BL% -b %C%\DO328JET_Exterior_doorrig_r6.blend --python %T%\dg_views.py -- %T%\views_r7b.json %R%\rv %%M before %TEX% > %R%\log_vb_before_%%M.txt 2>&1
echo DONE > %R%\r7v.done

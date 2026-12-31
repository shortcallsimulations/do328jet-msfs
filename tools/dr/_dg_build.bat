@echo off
rem DO328JET main door hinge-end look fix r1 (the author 2026-11-21: "skin under the stairs"; picked the look fix): build on the main (read only) -> review renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\doorgap
set CAND=%C%\DO328JET_Exterior_doorgap.blend
set R=C:\dev\do328jet\_stage\doorgap\r1
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
if not exist %C% mkdir %C%
if not exist %R% mkdir %R%
del %R%\dg.done 2>nul
%BL% -b %MAIN% --python %T%\doorgap_build.py -- %CAND% %R%\doorgap_build_log.json > %R%\log_build.txt 2>&1
for %%M in (open closed) do %BL% -b %MAIN% --python %T%\dg_views.py -- %T%\views_dg.json %R% %%M before %TEX% > %R%\log_v_before_%%M.txt 2>&1
%BL% -b %MAIN% --python %T%\pm_render_r4.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %R%\pm_before %TEX% > %R%\log_pm_before.txt 2>&1
if not exist %CAND% goto end
for %%M in (open closed) do %BL% -b %CAND% --python %T%\dg_views.py -- %T%\views_dg.json %R% %%M after %TEX% > %R%\log_v_after_%%M.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %R%\pm_after %TEX% > %R%\log_pm_after.txt 2>&1
:end
echo DONE > %R%\dg.done

@echo off
rem DO328JET AC external power receptacle r1 candidate (the author 2026-11-21 "Yes please"): build on the main (read only) -> review renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\gse
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\acr
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
if not exist %C% mkdir %C%
del %C%\acr.done 2>nul
%BL% -b %MAIN% --python %T%\acr_build.py -- %C%\DO328JET_Exterior_acr.blend %C%\acr_build_log.json > %C%\log_build.txt 2>&1
%BL% -b %MAIN% --python %T%\acr_views.py -- %T%\views_acr.json %C%\r before %TEX% > %C%\log_v_before.txt 2>&1
if not exist %C%\DO328JET_Exterior_acr.blend goto end
for %%M in (closed open manual) do %BL% -b %C%\DO328JET_Exterior_acr.blend --python %T%\acr_views.py -- %T%\views_acr.json %C%\r %%M %TEX% > %C%\log_v_%%M.txt 2>&1
:end
echo DONE > %C%\acr.done

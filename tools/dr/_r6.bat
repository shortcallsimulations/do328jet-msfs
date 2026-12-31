@echo off
rem DO328JET main door r6 (the author 2026-11-23 "Real hinge in the floor"): stairs on a fixed pin inside the floor edge + r5 details.
rem Built on the r4 candidate (read only) in the background; main untouched.  Renders: before = r5 candidate, after = r6; both photo matches.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set C=D:\do328_work\doorrig
set SRC=%C%\DO328JET_Exterior_doorrig_r4.blend
set PREV=%C%\DO328JET_Exterior_doorrig_r5.blend
set CAND=%C%\DO328JET_Exterior_doorrig_r6.blend
set R=C:\dev\do328jet\_stage\doorrig\r6
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
if not exist %R% mkdir %R%
del %R%\r6.done 2>nul
del %CAND% 2>nul
%BL% -b %SRC% --python %T%\r6_build.py -- %T%\r6_parts.json %CAND% %R%\r6_build_log.json > %R%\log_build.txt 2>&1
if not exist %CAND% goto end
for %%M in (open closed f60 f80) do %BL% -b %CAND% --python %T%\dg_views.py -- %T%\views_r6.json %R%\rv %%M after %TEX% > %R%\log_v_after_%%M.txt 2>&1
for %%M in (open closed f60 f80) do %BL% -b %PREV% --python %T%\dg_views.py -- %T%\views_r6.json %R%\rv %%M before %TEX% > %R%\log_v_before_%%M.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %R%\pm_after %TEX% > %R%\log_pm_after.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- %T%\pm2_cam.json %R%\pm2 %TEX% > %R%\log_pm2.txt 2>&1
:end
echo DONE > %R%\r6.done

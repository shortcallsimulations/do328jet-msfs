@echo off
rem DO328JET main door r5b: rebuild (per-component slot booleans, crank on the existing housing) + after renders; the r4 "before"
rem renders from _r5_build.bat are reused, plus the new sill view.  Main untouched.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set C=D:\do328_work\doorrig
set SRC=%C%\DO328JET_Exterior_doorrig_r4.blend
set CAND=%C%\DO328JET_Exterior_doorrig_r5.blend
set R=C:\dev\do328jet\_stage\doorrig\r5
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
del %R%\r5b.done 2>nul
del %CAND% 2>nul
del /q %R%\rv\after_* 2>nul
rmdir /s /q %R%\pm_after 2>nul
rmdir /s /q %R%\pm2 2>nul
%BL% -b %SRC% --python %T%\r5_build.py -- %T%\r5_parts.json %CAND% %R%\r5_build_log.json > %R%\log_build.txt 2>&1
if not exist %CAND% goto end
for %%M in (open closed f20 f40 f60 f80) do %BL% -b %CAND% --python %T%\dg_views.py -- %T%\views_r5.json %R%\rv %%M after %TEX% > %R%\log_v_after_%%M.txt 2>&1
%BL% -b %SRC% --python %T%\dg_views.py -- %T%\views_r5_h3.json %R%\rv open before %TEX% > %R%\log_v_before_h3.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %R%\pm_after %TEX% > %R%\log_pm_after.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- %T%\pm2_cam.json %R%\pm2 %TEX% > %R%\log_pm2.txt 2>&1
:end
echo DONE > %R%\r5b.done

@echo off
rem DO328JET main door re-rig r4 (r3 + open top riser: the panel is the fuselage, side-on photo 2026-11-22): build on the main (read only),
rem candidate review renders, both photo matches (Key Lime + the side-on 328-100).  The "before" renders of r2 are reused (main unchanged).
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\tools\dr
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set C=D:\do328_work\doorrig
set CAND=%C%\DO328JET_Exterior_doorrig_r4.blend
set R=C:\dev\do328jet\_stage\doorrig\r4
set TEX=C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_ALBD.PNG
if not exist %C% mkdir %C%
if not exist %R% mkdir %R%
del %R%\dr4.done 2>nul
del %CAND% 2>nul
%BL% -b %MAIN% --python %T%\doorrig_build.py -- %CAND% %R%\doorrig_build_log.json %R%\open_geo.npz > %R%\log_build.txt 2>&1
if not exist %CAND% goto end
for %%M in (open closed) do %BL% -b %CAND% --python %T%\dg_views.py -- %T%\views_dr.json %R% %%M after %TEX% > %R%\log_v_after_%%M.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- C:\dev\do328jet\_stage\v186d\pm\pm_cam.json %R%\pm_after %TEX% > %R%\log_pm_after.txt 2>&1
%BL% -b %CAND% --python %T%\pm_render_r4.py -- %T%\pm2_cam.json %R%\pm2 %TEX% > %R%\log_pm2.txt 2>&1
:end
echo DONE > %R%\dr4.done

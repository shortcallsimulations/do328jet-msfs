@echo off
rem DO328JET wing boot r1d (r1c UVs + root outer surface 1.5 mm off the wing LE): review copy from the main (never saved) + renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v192b
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\bootuv1
if exist %W%\run_r1d.done del %W%\run_r1d.done
if exist %W%\bootuv_r1d.blend del %W%\bootuv_r1d.blend
%BL% -b %MAIN% --python %T%\boot_uv_build.py -- %W%\bootuv_r1d.blend %W%\bootuv_r1d_report.json > %W%\log_build_r1d.txt 2>&1
if not exist %W%\bootuv_r1d.blend goto fail
%BL% -b %W%\bootuv_r1d.blend --python %T%\boot_views.py -- %W%\rend r1d > %W%\log_views_r1d.txt 2>&1
if not exist %W%\rend\now_root_end.png %BL% -b %MAIN% --python %T%\boot_views.py -- %W%\rend now > %W%\log_views_now2.txt 2>&1
echo OK > %W%\run_r1d.done
goto end
:fail
echo FAIL > %W%\run_r1d.done
:end

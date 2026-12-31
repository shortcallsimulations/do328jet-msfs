@echo off
rem DO328JET wing boot UV fix r1 (root extension / pylon bridge collapsed UVs): review copy from the main (never saved) + renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v192b
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\bootuv1
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
if exist %W%\bootuv_r1.blend del %W%\bootuv_r1.blend
%BL% -b %MAIN% --python %T%\boot_uv_build.py -- %W%\bootuv_r1.blend %W%\bootuv_r1_report.json > %W%\log_build.txt 2>&1
if not exist %W%\bootuv_r1.blend goto fail
if "%1"=="norender" goto ok
%BL% -b %W%\bootuv_r1.blend --python %T%\boot_views.py -- %W%\rend r1 > %W%\log_views_r1.txt 2>&1
if not exist %W%\rend\now_front_far.png %BL% -b %MAIN% --python %T%\boot_views.py -- %W%\rend now > %W%\log_views_now.txt 2>&1
:ok
echo OK > %W%\run.done
goto end
:fail
echo FAIL > %W%\run.done
:end

@echo off
rem DO328JET cargo door opening r1 (forward slot flange + frames under the header): review copy from the main (never saved) + renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v192g
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\cargogap1
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
if exist %W%\cargo_r1.blend del %W%\cargo_r1.blend
%BL% -b %MAIN% --python %T%\cargo_build.py -- %W%\cargo_r1.blend %W%\cargo_r1_report.json > %W%\log_build.txt 2>&1
if not exist %W%\cargo_r1.blend goto fail
if "%1"=="norender" goto ok
%BL% -b %W%\cargo_r1.blend --python %T%\cargo_views.py -- %W%\rend r1 > %W%\log_views_r1.txt 2>&1
if not exist %W%\rend\now_header.png %BL% -b %MAIN% --python %T%\cargo_views.py -- %W%\rend now > %W%\log_views_now.txt 2>&1
:ok
echo OK > %W%\run.done
goto end
:fail
echo FAIL > %W%\run.done
:end

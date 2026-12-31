@echo off
rem DO328JET glareshield chronometer r1 (LCD / legends 1.0 mm off the face plate): review copy from the main (never saved) + renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v192c
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\chrono1
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
%BL% -b %MAIN% --python %T%\chrono_build.py -- %W%\chrono_r1.blend %W%\chrono_r1_report.json > %W%\log_build.txt 2>&1
if not exist %W%\chrono_r1.blend goto fail
%BL% -b %MAIN% --python %T%\chrono_views.py -- %W%\rend main > %W%\log_views_main.txt 2>&1
%BL% -b %W%\chrono_r1.blend --python %T%\chrono_views.py -- %W%\rend r1 > %W%\log_views_r1.txt 2>&1
echo OK > %W%\run.done
goto end
:fail
echo FAIL > %W%\run.done
:end

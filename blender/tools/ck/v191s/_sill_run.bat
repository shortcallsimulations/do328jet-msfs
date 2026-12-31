@echo off
rem DO328JET main-door sill closure candidate: build the review copy from the main (never saved) + before / after review renders.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v191s
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\sill1
if not exist %W% mkdir %W%
if exist %W%\run.done del %W%\run.done
echo start > %W%\run.log
%BL% -b %MAIN% --python %T%\sill_build.py -- %W%\sill_r4.blend %W%\sill_r4_report.json > %W%\log_build.txt 2>&1
if not exist %W%\sill_r4.blend goto fail
echo built >> %W%\run.log
%BL% -b %MAIN% --python %T%\sill_views.py -- %W%\rend main > %W%\log_views_main.txt 2>&1
%BL% -b %W%\sill_r4.blend --python %T%\sill_views.py -- %W%\rend r4 > %W%\log_views_r4.txt 2>&1
echo ALLDONE >> %W%\run.log
goto end
:fail
echo FAIL >> %W%\run.log
:end
echo DONE > %W%\run.done

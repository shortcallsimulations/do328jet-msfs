@echo off
rem DO328JET dorsal candidate C6 (C5 + bulge + notch trace): review copy from the PRE-C5 main backup (never saved) + renders + check.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v191d
set BASE=D:\do328_work\deploy_backups\_main_pre_v191d\DO328JET_Exterior.blend
set W=D:\do328_work\dorsal1
if exist %W%\c6.done del %W%\c6.done
%BL% -b %BASE% --python %T%\dorsal_build.py -- %T%\dorsal_c6_shape.npz %W%\dorsal_c6.blend %W%\dorsal_c6_report.json C6 > %W%\log_build_c6.txt 2>&1
if not exist %W%\dorsal_c6.blend goto fail
%BL% -b %W%\dorsal_c6.blend --python %T%\dorsal_views.py -- %W%\rend c6 > %W%\log_views_c6.txt 2>&1
%BL% -b %W%\dorsal_c6.blend --python %T%\dorsal_check.py -- %T%\dorsal_c6_shape.npz %W%\c6_check.json > %W%\log_check_c6.txt 2>&1
echo OK > %W%\c6.done
goto end
:fail
echo FAIL > %W%\c6.done
:end

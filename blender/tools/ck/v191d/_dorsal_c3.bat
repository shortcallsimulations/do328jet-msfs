@echo off
rem DO328JET dorsal candidate C3: review copy from the main (never saved) + review renders + check.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v191d
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dorsal1
if exist %W%\c3.done del %W%\c3.done
%BL% -b %MAIN% --python %T%\dorsal_build.py -- %T%\dorsal_c1_normals.npz %W%\dorsal_c3.blend %W%\dorsal_c3_report.json C3 > %W%\log_build_c3.txt 2>&1
if not exist %W%\dorsal_c3.blend goto fail
%BL% -b %W%\dorsal_c3.blend --python %T%\dorsal_views.py -- %W%\rend c3 > %W%\log_views_c3.txt 2>&1
%BL% -b %W%\dorsal_c3.blend --python %T%\dorsal_check.py -- %T%\dorsal_c1_normals.npz %W%\c3_check.json > %W%\log_check_c3.txt 2>&1
echo OK > %W%\c3.done
goto end
:fail
echo FAIL > %W%\c3.done
:end

@echo off
rem DO328JET dorsal candidates C1 + C2: review copies from the main (never saved) + review renders of main / c1 / c2.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v191d
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dorsal1
if exist %W%\c2.done del %W%\c2.done
if exist %W%\rend rmdir /s /q %W%\rend
%BL% -b %MAIN% --python %T%\dorsal_build.py -- %T%\dorsal_c1_normals.npz %W%\dorsal_c2.blend %W%\dorsal_c2_report.json C2 > %W%\log_build_c2.txt 2>&1
if not exist %W%\dorsal_c2.blend goto fail
%BL% -b %MAIN% --python %T%\dorsal_views.py -- %W%\rend main > %W%\log_views_main.txt 2>&1
%BL% -b %W%\dorsal_c1.blend --python %T%\dorsal_views.py -- %W%\rend c1 > %W%\log_views_c1.txt 2>&1
%BL% -b %W%\dorsal_c2.blend --python %T%\dorsal_views.py -- %W%\rend c2 > %W%\log_views_c2.txt 2>&1
echo OK > %W%\c2.done
goto end
:fail
echo FAIL > %W%\c2.done
:end

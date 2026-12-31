@echo off
rem DO328JET dorsal fin review renders of the MAIN (read-only, never saved): baseline before any candidate.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\ck\v191d
set MAIN=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dorsal1
if not exist %W% mkdir %W%
if exist %W%\base.done del %W%\base.done
%BL% -b %MAIN% --python %T%\dorsal_views.py -- %W%\rend main > %W%\log_views_main.txt 2>&1
echo DONE > %W%\base.done

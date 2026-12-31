@echo off
rem Door-area pass (overnight 2026-11-16): survey + before renders on main (read-only, nothing saved)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dr1
set R=C:\dev\do328jet\_stage\v186d
set TX=C:\dev\do328jet\blender\tex\cabdec
if not exist %W% mkdir %W%
if exist %W%\survey.done del %W%\survey.done
%BL% -b %M% --python %T%\dr_survey.py -- %W%\survey.json > %W%\survey.log 2>&1
%BL% -b %M% --python %T%\dr_views.py -- %R%\before %TX%\DO328_CAB_CARGO_ALBD.PNG %TX%\DO328_CAB_DECALS_ALBD.PNG > %W%\views_before.log 2>&1
echo DONE > %W%\survey.done

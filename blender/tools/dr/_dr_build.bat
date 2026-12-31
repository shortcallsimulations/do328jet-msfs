@echo off
rem Door-area pass r1: build the review copy from main (main untouched) + after renders
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dr1
set R=C:\dev\do328jet\_stage\v186d
set TX=C:\dev\do328jet\blender\tex\cabdec
if exist %W%\build.done del %W%\build.done
if exist %W%\dr_r1.blend del %W%\dr_r1.blend
%BL% -b %M% --python %T%\dr_build.py -- %T%\fsb_r2.json %W%\dr_r1.blend %W%\dr_r1.json > %W%\build.log 2>&1
if exist %W%\dr_r1.blend %BL% -b %W%\dr_r1.blend --python %T%\dr_views.py -- %R%\after %TX%\DO328_CAB_CARGO_ALBD.PNG %TX%\DO328_CAB_DECALS_ALBD.PNG > %W%\views_after.log 2>&1
%BL% -b %M% --python %T%\dr_views.py -- %R%\before2 %TX%\DO328_CAB_CARGO_ALBD.PNG %TX%\DO328_CAB_DECALS_ALBD.PNG > %W%\views_before2.log 2>&1
echo DONE > %W%\build.done

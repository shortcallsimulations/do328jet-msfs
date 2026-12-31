@echo off
rem Door-area pass r2: rail hinge arms (smaller, both sides) on top of dr_r1.blend + rail renders r1 / r2
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\dr1
set R=C:\dev\do328jet\_stage\v186d
if exist %W%\build2.done del %W%\build2.done
if exist %W%\dr_r2.blend del %W%\dr_r2.blend
%BL% -b %W%\dr_r1.blend --python %T%\dr_build2.py -- %M% %W%\dr_r2.blend %W%\dr_r2.json > %W%\build2.log 2>&1
%BL% -b %W%\dr_r1.blend --python %T%\dr_views2.py -- %R%\rail_r1 > %W%\views2_r1.log 2>&1
if exist %W%\dr_r2.blend %BL% -b %W%\dr_r2.blend --python %T%\dr_views2.py -- %R%\rail_r2 > %W%\views2_r2.log 2>&1
echo DONE > %W%\build2.done

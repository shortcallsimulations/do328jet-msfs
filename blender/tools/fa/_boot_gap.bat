@echo off
rem pylon boot gap r1: build the review copy from main, then before / after renders
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\fa
set W=D:\do328_work\fa
set R=C:\dev\do328jet\_stage\v180\boot
if exist %W%\boot_gap.done del %W%\boot_gap.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\boot_gap_build.py -- %W%\boot_r1.blend > %W%\boot_gap_build.log 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python %T%\boot_gap_views.py -- %R%\before > %W%\boot_gap_views_b.log 2>&1
if exist %W%\boot_r1.blend %BL% -b %W%\boot_r1.blend --python %T%\boot_gap_views.py -- %R%\after > %W%\boot_gap_views_a.log 2>&1
echo DONE > %W%\boot_gap.done

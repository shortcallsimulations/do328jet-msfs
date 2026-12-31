@echo off
rem FA jump-seat area r4: review copy from main, then before / after renders (read-only on main)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\fa
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\fa
set R=C:\dev\do328jet\_stage\v180\fa4
if exist %W%\fa_r4.done del %W%\fa_r4.done
%BL% -b %M% --python %T%\fa_r4_build.py -- %M% %W%\fa_r4.blend > %W%\fa_r4_build.log 2>&1
if exist %W%\fa_r4.blend %BL% -b %W%\fa_r4.blend --python %T%\fa_r4_views.py -- %R%\after > %W%\fa_r4_views_a.log 2>&1
%BL% -b %M% --python %T%\fa_r4_views.py -- %R%\before > %W%\fa_r4_views_b.log 2>&1
echo DONE > %W%\fa_r4.done

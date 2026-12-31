@echo off
rem FA jump-seat area r4d: seat flare + pan + r8 pictograms (review copy from main; renders with the r8 atlas from _stage)
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\fa
set M=C:\dev\do328jet_model\DO328JET_Exterior.blend
set W=D:\do328_work\fa
set R=C:\dev\do328jet\_stage\v180\fa4d
set ATL=C:\dev\do328jet\_stage\v180\fa4\tex\DO328_CAB_DECALS_ALBD_r8.png
if exist %W%\fa_r4d.done del %W%\fa_r4d.done
%BL% -b %M% --python %T%\fa_r4_build.py -- %M% %W%\fa_r4d.blend > %W%\fa_r4d_build.log 2>&1
if exist %W%\fa_r4d.blend %BL% -b %W%\fa_r4d.blend --python %T%\fa_r4_views.py -- %R%\after %ATL% > %W%\fa_r4d_views.log 2>&1
echo DONE > %W%\fa_r4d.done

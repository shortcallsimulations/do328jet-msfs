@echo off
rem DO328JET main door r8c candidate (the author 2026-11-29 "Yes": two-pivot hinge + grey entry floor).  Main is only READ.
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set M="C:\dev\do328jet_model\DO328JET_Exterior.blend"
set C="D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r8c.blend"
set S=C:\dev\do328jet\_stage\r8c
set S8=C:\dev\do328jet\_stage\r8
set F=C:\dev\do328jet\_stage\fa_clr
if exist %S%\rv\R8C_DONE.txt del %S%\rv\R8C_DONE.txt
if not exist %S%\rv mkdir %S%\rv
%B% -b %M% --python %S%\r8c_build.py -- %S%\r8c_parts.json %C% %S%\r8c_build.json > %S%\r8c_build.log 2>&1
if not exist %C% goto end
%B% -b %C% --python %S8%\r8_floorviews.py -- %S%\rv\floor_r8c > %S%\rv_fl.log 2>&1
%B% -b %C% --python %F%\fa_pano_view.py -- %S%\rv\pano_r8c > %S%\rv_pano.log 2>&1
%B% -b %C% --python %F%\fa_clr.py -- %S%\rv\fa_clr_r8c.json > %S%\rv_clr.log 2>&1
%B% -b %C% --python %S8%\r8_views.py -- %S%\rv\after > %S%\rv_after.log 2>&1
%B% -b %C% --python %S8%\r8_swing.py -- %S%\rv\after > %S%\rv_sw.log 2>&1
:end
echo done > %S%\rv\R8C_DONE.txt

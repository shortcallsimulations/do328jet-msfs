@echo off
rem DO328JET side framing step 1: panel3 r2 rebuilt on the v1.51b main, then the side pieces brought back (fit_r1.py) + renders.  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\rend1
if not exist %W% mkdir %W%
if not exist %S% mkdir %S%
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\panel3\panel3_build_r2.py -- save %W%\p3r2_v151b.blend %W%\p3r2_v151b.json > %W%\log_p3r2.txt 2>&1
%BL% -b %W%\p3r2_v151b.blend --factory-startup --python %CK%\sidefr\fit_r1.py -- %W%\fit_r1.blend %W%\fit_r1.json > %W%\log_fit1.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% now %CK%\sidefr\views_sidefr.json all own_int_simamb > %W%\log_r_now.txt 2>&1
%BL% -b %W%\fit_r1.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% fit1 %CK%\sidefr\views_sidefr.json all own_int_simamb > %W%\log_r_fit1.txt 2>&1
echo DONE > %W%\fit1.done

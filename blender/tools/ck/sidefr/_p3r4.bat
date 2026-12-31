@echo off
rem DO328JET panel3 r4 (joint in the PFD-placard gap; wings' outer edge from the blue front photo; side framing hidden as r2) on main + dumps + renders.  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\rend6
set DU=C:\dev\do328jet\_stage\sidefr\dump
if not exist %S% mkdir %S%
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\panel3\panel3_build_r4.py -- save %W%\p3r4.blend %W%\p3r4.json > %W%\log_p3r4.txt 2>&1
%BL% -b %W%\p3r4.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- %DU%\dump_p3r4.npz > %W%\log_dump_p3r4.txt 2>&1
%BL% -b %W%\p3r4.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% p3r4 %CK%\sidefr\views_sidefr2.json all own_int_simamb > %W%\log_r_p3r4.txt 2>&1
echo DONE > %W%\p3r4.done

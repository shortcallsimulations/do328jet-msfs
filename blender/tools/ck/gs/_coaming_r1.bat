@echo off
rem DO328JET glareshield coaming flat sections r1 on a COPY of main (main untouched) + dump for cloud renders.  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\gs
set DU=C:\dev\do328jet\_stage\gs
if not exist %W% mkdir %W%
if not exist %DU% mkdir %DU%
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\gs\coaming_flat_r1.py -- %W%\coaming_r1.blend %DU%\coaming_r1.json > %W%\log_cr1.txt 2>&1
%BL% -b %W%\coaming_r1.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- %DU%\dump_cr1.npz > %W%\log_dump_cr1.txt 2>&1
echo DONE > %W%\cr1.done

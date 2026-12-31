@echo off
rem DO328JET side framing: read-only cockpit geometry dumps (main + fit_r2) for cloud analysis.  Nothing is saved to any .blend.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\dump
if not exist %S% mkdir %S%
%BL% -b %W%\fit_r2.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- %S%\dump_fit2.npz > %W%\log_dump_fit2.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- %S%\dump_main.npz > %W%\log_dump_main.txt 2>&1
echo DONE > %W%\dump.done

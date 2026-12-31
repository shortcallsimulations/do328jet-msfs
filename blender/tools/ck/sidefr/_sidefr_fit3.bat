@echo off
rem DO328JET side framing r3: stow door eased clear of the wing edge, r2 cut, side return face (fit_r3.py) on fit_r1.blend + renders + dump.  NOT deployed.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set CK=C:\dev\do328jet\blender\tools\ck
set W=D:\do328_work\sidefr
set S=C:\dev\do328jet\_stage\sidefr\rend3
if not exist %S% mkdir %S%
%BL% -b %W%\fit_r1.blend --factory-startup --python %CK%\sidefr\fit_r3.py -- %W%\fit_r3.blend %W%\fit_r3.json > %W%\log_fit3.txt 2>&1
%BL% -b %W%\fit_r3.blend --factory-startup --python %CK%\sidefr\dump_cock.py -- C:\dev\do328jet\_stage\sidefr\dump\dump_fit3.npz > %W%\log_dump_fit3.txt 2>&1
%BL% -b %W%\fit_r3.blend --factory-startup --python %CK%\ext2\texset_view_r5f.py -- D:\do328_work\v1494b\maps %S% fit3 %CK%\sidefr\views_sidefr2.json all own_int_simamb > %W%\log_r_fit3.txt 2>&1
echo DONE > %W%\fit3.done

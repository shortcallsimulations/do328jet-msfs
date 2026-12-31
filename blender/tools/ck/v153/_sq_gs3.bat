@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\gs3.done del %W%\gs3.done
%BL% -b %W%\v153_f2.blend --factory-startup --python %D%\sq_gsstitch.py -- %W%\v153_g3.blend %W%\v153_g3.json > %W%\log_g4.txt 2>&1
%BL% -b %W%\v153_g3.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\gs g3 %D%\views_sq.json gs_lh,gs_lh_seat,gs_rh look > %W%\log_gs_r4.txt 2>&1
echo DONE > %W%\gs3.done

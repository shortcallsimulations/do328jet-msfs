@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\gs4.done del %W%\gs4.done
%BL% -b %W%\v153_f2.blend --factory-startup --python %D%\sq_gsweld.py -- %W%\v153_g4.blend %W%\v153_g4.json > %W%\log_g5.txt 2>&1
%BL% -b %W%\v153_g4.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\gs g4 %D%\views_sq.json gs_lh,gs_lh_seat,gs_rh look > %W%\log_gs_r5.txt 2>&1
echo DONE > %W%\gs4.done

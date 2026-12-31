@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\gs.done del %W%\gs.done
%BL% -b %W%\v153_f2.blend --factory-startup --python %D%\sq_gsrebuild.py -- %W%\v153_g.blend %W%\v153_g.json > %W%\log_g2.txt 2>&1
%BL% -b %W%\v153_f2.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\gs f2 %D%\views_sq.json gs_lh,gs_lh_seat,gs_rh look > %W%\log_gs_r1.txt 2>&1
%BL% -b %W%\v153_g.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\gs g %D%\views_sq.json gs_lh,gs_lh_seat,gs_rh look > %W%\log_gs_r2.txt 2>&1
echo DONE > %W%\gs.done

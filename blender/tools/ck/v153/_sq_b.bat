@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\b.done del %W%\b.done
%BL% -b %W%\v153_a.blend --factory-startup --python %D%\sq_backing.py -- %W%\v153_b.blend %W%\v153_b.json > %W%\log_b.txt 2>&1
%BL% -b %W%\v153_b.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\bk fb %D%\views_sq.json win_lh,win_rh,hdr_lh,aft_lh,top_lh id,look > %W%\log_b_r.txt 2>&1
echo DONE > %W%\b.done

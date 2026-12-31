@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\g.done del %W%\g.done
%BL% -b %W%\v153_f.blend --factory-startup --python D:\do328_work\sw5\objhash_sw5.py -- %W%\oh_v153f.json > %W%\log_g_oh.txt 2>&1
%BL% -b %W%\v153_f.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\fin f %D%\views_sq.json win_lh,win_rh,hdr_lh,fwd_lh,top_lh,fwd_rh,nose_ext_l,nose_ext look,id > %W%\log_g_r.txt 2>&1
echo DONE > %W%\g.done

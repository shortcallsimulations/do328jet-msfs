@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\a.done del %W%\a.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python %D%\sq_caps.py -- %W%\caps_show.blend %W%\v153_a.blend %W%\v153_a.json > %W%\log_a.txt 2>&1
%BL% -b %W%\caps_show.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\caps cs %D%\views_sq.json fwd_lh,top_lh,fwd_rh,nose_ext_l,nose_ext look > %W%\log_a_r1.txt 2>&1
%BL% -b %W%\v153_a.blend --factory-startup --python %D%\sq_diag.py -- C:\dev\do328jet\_stage\v153\caps fa %D%\views_sq.json fwd_lh,top_lh,fwd_rh,nose_ext_l,nose_ext look,id > %W%\log_a_r2.txt 2>&1
echo DONE > %W%\a.done

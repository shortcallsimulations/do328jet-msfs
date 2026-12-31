@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\f.done del %W%\f.done
%BL% -b %W%\v153_e.blend --factory-startup --python %D%\sq_glass2.py -- %W%\v153_f.blend %W%\v153_f.json > %W%\log_f.txt 2>&1
%BL% -b %W%\v153_f.blend --factory-startup --python %D%\zscan.py -- C:\dev\do328jet\_stage\v153\zscan_f.json > %W%\log_f_z.txt 2>&1
echo DONE > %W%\f.done

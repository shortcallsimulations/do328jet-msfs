@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\d.done del %W%\d.done
:wait
if not exist %W%\c.done (timeout /t 5 /nobreak > nul & goto wait)
%BL% -b %W%\v153_c.blend --factory-startup --python %D%\sq_glass.py -- %W%\v153_d.blend %W%\v153_d.json > %W%\log_d.txt 2>&1
%BL% -b %W%\v153_d.blend --factory-startup --python %D%\zscan.py -- %W%\zscan_d.json > %W%\log_d_z.txt 2>&1
echo DONE > %W%\d.done

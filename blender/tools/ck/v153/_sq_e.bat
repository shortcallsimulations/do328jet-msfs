@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\e.done del %W%\e.done
:wait
if not exist %W%\d.done (timeout /t 5 /nobreak > nul & goto wait)
%BL% -b %W%\v153_d.blend --factory-startup --python %D%\sq_gsface.py -- %W%\v153_e.blend %W%\v153_e.json > %W%\log_e.txt 2>&1
echo DONE > %W%\e.done

@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set D=C:\dev\do328jet\blender\tools\ck\v153
set W=D:\do328_work\v153
if exist %W%\h.done del %W%\h.done
:wait
if not exist %W%\g.done (timeout /t 5 /nobreak > nul & goto wait)
%BL% -b %W%\v153_b.blend --factory-startup --python %D%\sq_ext.py -- %W%\v153_c2.blend %W%\v153_c2.json nofairing > %W%\log_c2.txt 2>&1
%BL% -b %W%\v153_c2.blend --factory-startup --python %D%\sq_glass.py -- %W%\v153_d2.blend %W%\v153_d2.json > %W%\log_d2.txt 2>&1
%BL% -b %W%\v153_d2.blend --factory-startup --python %D%\sq_gsface.py -- %W%\v153_e2.blend %W%\v153_e2.json > %W%\log_e2.txt 2>&1
%BL% -b %W%\v153_e2.blend --factory-startup --python %D%\sq_glass2.py -- %W%\v153_f2.blend %W%\v153_f2.json > %W%\log_f2.txt 2>&1
%BL% -b %W%\v153_f2.blend --factory-startup --python D:\do328_work\sw5\objhash_sw5.py -- %W%\oh_v153f2.json > %W%\log_f2_oh.txt 2>&1
echo DONE > %W%\h.done

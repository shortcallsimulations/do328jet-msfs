@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set W=D:\do328_work\v153
:wait
if not exist %W%\fin.done (timeout /t 5 /nobreak > nul & goto wait)
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\doorchk.py -- %W%\doorchk_main.json > %W%\log_dc1.txt 2>&1
%BL% -b %W%\v153f.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\doorchk.py -- %W%\doorchk_v153.json > %W%\log_dc2.txt 2>&1
echo DONE > %W%\dc.done

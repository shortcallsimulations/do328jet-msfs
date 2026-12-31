@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set W=D:\do328_work\v153
if exist %W%\fin.done del %W%\fin.done
%BL% -b %W%\v153_f2.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\v153_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %W%\v153f.blend > %W%\log_fin.txt 2>&1
%BL% -b %W%\v153f.blend --factory-startup --python D:\do328_work\sw5\objhash_sw5.py -- %W%\oh_v153f_fin.json > %W%\log_fin_oh.txt 2>&1
echo DONE > %W%\fin.done

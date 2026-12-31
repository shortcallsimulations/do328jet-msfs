@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set W=D:\do328_work\v153
if exist %W%\fin2.done del %W%\fin2.done
%BL% -b %W%\v153_g4.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\v153_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %W%\v153g.blend > %W%\log_fin2.txt 2>&1
%BL% -b %W%\v153g.blend --factory-startup --python D:\do328_work\sw5\objhash_sw5.py -- %W%\oh_v153g.json > %W%\log_fin2_oh.txt 2>&1
echo DONE > %W%\fin2.done

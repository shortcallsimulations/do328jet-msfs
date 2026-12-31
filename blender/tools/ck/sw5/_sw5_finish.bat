@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set W=D:\do328_work\sw5
if exist %W%\fin.done del %W%\fin.done
%BL% -b %W%\sw5_r4.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\sw5\sw5_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend %W%\sw5_r4f.blend > %W%\log_fin.txt 2>&1
%BL% -b %W%\sw5_r4f.blend --factory-startup --python %W%\objhash_sw5.py -- %W%\oh_r4f.json > %W%\log_oh_r4f.txt 2>&1
echo DONE > %W%\fin.done

@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b D:\do328_work\gs\coaming_r6.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\gs\_coaming_r6_finish.py -- C:\dev\do328jet_model\DO328JET_Exterior.blend D:\do328_work\gs\coaming_r6f.blend > D:\do328_work\gs\log_cr6f.txt 2>&1
echo DONE > D:\do328_work\gs\cr6f.done

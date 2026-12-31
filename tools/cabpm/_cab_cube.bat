@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if not exist D:\do328_work\cabpm mkdir D:\do328_work\cabpm
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\cabpm\cab_cube.py -- %* > D:\do328_work\cabpm\log_cube.txt 2>&1
echo DONE > D:\do328_work\cabpm\cube.done

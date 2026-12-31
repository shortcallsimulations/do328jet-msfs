@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if not exist D:\do328_work\cabpm mkdir D:\do328_work\cabpm
del D:\do328_work\cabpm\views_%2.done 2>nul
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\tools\cabpm\cab_views.py -- C:\dev\do328jet\tools\cabpm\%1 D:\do328_work\cabpm\%2 > D:\do328_work\cabpm\log_views_%2.txt 2>&1
echo DONE > D:\do328_work\cabpm\views_%2.done

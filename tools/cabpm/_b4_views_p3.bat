@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
del D:\do328_work\cab_b4\b4p3.done 2>nul
%BL% -b D:\do328_work\cab_b4\DO328JET_Exterior_cabB4.blend --python C:\dev\do328jet\tools\cabpm\cab_views.py -- C:\dev\do328jet\tools\cabpm\views_b4p.json D:\do328_work\cab_b4\after > D:\do328_work\cab_b4\log_after_p3.txt 2>&1
echo DONE > D:\do328_work\cab_b4\b4p3.done

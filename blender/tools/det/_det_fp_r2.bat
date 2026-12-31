@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if exist D:\do328_work\det\_fp_r2.done del D:\do328_work\det\_fp_r2.done
%BL% -b D:\do328_work\det\det_review_r2.blend --python C:\dev\do328jet\blender\tools\det\_fp_blend.py -- D:\do328_work\det\fp_review_r2.json > D:\do328_work\det\_fp_r2_log.txt 2>&1
echo DONE > D:\do328_work\det\_fp_r2.done

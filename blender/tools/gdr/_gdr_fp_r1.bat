@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
if exist D:\do328_work\gdr\_fp_r1.done del D:\do328_work\gdr\_fp_r1.done
%BL% -b D:\do328_work\gdr\gdr_review_r1.blend --python C:\dev\do328jet\blender\tools\det\_fp_blend.py -- D:\do328_work\gdr\fp_review_r1.json > D:\do328_work\gdr\_fp_r1_log.txt 2>&1
echo DONE > D:\do328_work\gdr\_fp_r1.done

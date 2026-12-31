@echo off
rem r4b: flip step re-hinged like the real one (the author's door video) on the r4a candidate + review renders (r4a and r4b).  Review copy only.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v187\r4b
if not exist %S% mkdir %S%
if exist %S%\r4b.done del %S%\r4b.done
%BL% -b D:\do328_work\dr1\dr_r4a.blend --python %T%\fs_rehinge.py -- D:\do328_work\dr1\dr_r4a.blend.json D:\do328_work\dr1\dr_r4b.blend %S%\rehinge_report.json > %S%\log_rehinge.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r4a.blend --python %T%\fs_views2.py -- %S% r4a > %S%\log_views_r4a.txt 2>&1
if exist D:\do328_work\dr1\dr_r4b.blend %BL% -b D:\do328_work\dr1\dr_r4b.blend --python %T%\fs_views2.py -- %S% r4b > %S%\log_views_r4b.txt 2>&1
echo DONE > %S%\r4b.done

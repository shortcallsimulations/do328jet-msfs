@echo off
rem r4c: flip step keys in three phases (pano21 closed pose kept, stands up during the swing, unfolds 90 deg) on the r4a candidate + review renders.  Review copy only.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v187\r4c
if not exist %S% mkdir %S%
if exist %S%\r4c.done del %S%\r4c.done
%BL% -b D:\do328_work\dr1\dr_r4a.blend --python %T%\fs_rekey.py -- D:\do328_work\dr1\dr_r4a.blend.json D:\do328_work\dr1\dr_r4c.blend %S%\rekey_report.json 46 58 > %S%\log_rekey.txt 2>&1
%BL% -b D:\do328_work\dr1\dr_r4a.blend --python %T%\fs_views3.py -- %S% r4a > %S%\log_views_r4a.txt 2>&1
if exist D:\do328_work\dr1\dr_r4c.blend %BL% -b D:\do328_work\dr1\dr_r4c.blend --python %T%\fs_views3.py -- %S% r4c > %S%\log_views_r4c.txt 2>&1
echo DONE > %S%\r4c.done

@echo off
rem r4c review animation frames (door_main 30-100, two cameras).  Read-only.
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set T=C:\dev\do328jet\blender\tools\dr
set S=C:\dev\do328jet\_stage\v187\r4c\anim
if not exist %S% mkdir %S%
if exist %S%\anim.done del %S%\anim.done
%BL% -b D:\do328_work\dr1\dr_r4c.blend --python %T%\fs_anim.py -- %S% r4c 30 100 1 > %S%\log_anim.txt 2>&1
echo DONE > %S%\anim.done

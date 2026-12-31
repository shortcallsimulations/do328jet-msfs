@echo off
rem read-only: corner-normal (shading) comparison r4 candidate vs r6 candidate on the edited objects
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\_stage\doorrig\r6
del %R%\nprobe.done 2>nul
%BL% -b --python C:\dev\do328jet\tools\dr\r6_nprobe.py -- D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r4.blend D:\do328_work\doorrig\DO328JET_Exterior_doorrig_r6.blend %R%\nprobe.json > %R%\log_nprobe.txt 2>&1
echo DONE > %R%\nprobe.done

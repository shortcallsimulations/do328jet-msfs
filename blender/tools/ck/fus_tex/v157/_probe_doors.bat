@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set O=D:\do328_work\fus157
if exist %O%\_probe.done del %O%\_probe.done
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --python C:\dev\do328jet\blender\tools\ck\fus_tex\v157\_probe_doors.py -- %O%\probe_doors.json > %O%\_probe_log.txt 2>&1
echo DONE > %O%\_probe.done

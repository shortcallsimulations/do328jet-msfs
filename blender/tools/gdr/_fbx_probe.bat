@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b --factory-startup --python C:\dev\do328jet\blender\tools\gdr\_fbx_probe.py -- C:\dev\do328jet_tex\meshes\GEAR_DOORS_r1.fbx D:\do328_work\gdr\fbx_probe_gdr.json > D:\do328_work\gdr\_probe_log.txt 2>&1
%BL% -b --factory-startup --python C:\dev\do328jet\blender\tools\gdr\_fbx_probe.py -- C:\dev\do328jet_tex\meshes\DETAILS_r2.fbx D:\do328_work\gdr\fbx_probe_det.json >> D:\do328_work\gdr\_probe_log.txt 2>&1
echo DONE > D:\do328_work\gdr\_probe.done

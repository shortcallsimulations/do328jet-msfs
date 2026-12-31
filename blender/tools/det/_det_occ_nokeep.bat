@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set M=C:\dev\do328jet_tex\meshes
if exist D:\do328_work\det\paint_r2\_nokeep.done del D:\do328_work\det\paint_r2\_nokeep.done
%BL% -b --factory-startup --python C:\dev\do328jet\blender\tools\det\_det_occ_nokeep.py -- %M%\DETAILS_occ_r2.fbx %M%\DETAILS_occ_r2_nolens.fbx %M%\DETAILS_r2_fbx.json > D:\do328_work\det\paint_r2\_nokeep_log.txt 2>&1
echo DONE > D:\do328_work\det\paint_r2\_nokeep.done

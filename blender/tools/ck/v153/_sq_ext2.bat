@echo off
set BL="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\v153\sq_diag.py -- C:\dev\do328jet\_stage\v153\ext2 m0 C:\dev\do328jet\blender\tools\ck\v153\views_sq2.json all id,idns,look > D:\do328_work\v153\log_ext2.txt 2>&1
%BL% -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture C:\dev\do328jet\_stage\v153\ext2 tx C:\dev\do328jet\blender\tools\ck\v153\views_ext2.json all own >> D:\do328_work\v153\log_ext2.txt 2>&1
echo DONE > D:\do328_work\v153\ext2.done

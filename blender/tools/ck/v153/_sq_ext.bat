@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b C:\dev\do328jet_model\DO328JET_Exterior.blend --factory-startup --python C:\dev\do328jet\blender\tools\ck\ext2\texset_view_r5f.py -- C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture C:\dev\do328jet\_stage\v153\ext m0 C:\dev\do328jet\blender\tools\ck\v153\views_ext.json all own > D:\do328_work\v153\log_ext.txt 2>&1
echo DONE > D:\do328_work\v153\ext.done

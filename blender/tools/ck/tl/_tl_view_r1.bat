@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\tl\_tl_view.py" -- "C:\dev\do328jet\_stage\tl\maps_r1" "C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture\DO328_FUS_NORM.PNG" "D:\do328_work\review\tl_r1" tl all > "D:\do328_work\tl\log_view_r1.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\tl_r1" "C:\dev\do328jet\blender\review\_jpg\tl_r1" 0.9 > "D:\do328_work\tl\log_jpg_r1.txt" 2>&1
echo done > "D:\do328_work\tl\_view_r1_done.txt"

@echo off
if not exist "D:\do328_work\cab2" mkdir "D:\do328_work\cab2"
if not exist "D:\do328_work\review\cab2" mkdir "D:\do328_work\review\cab2"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\cab\_cab2_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_cab2_tmp.blend" "D:\do328_work\cab2\_cab2_build_result.json" > "D:\do328_work\cab2\_build_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cab\cab_c2_views.json" "D:\do328_work\review\cab2" before > "D:\do328_work\cab2\_rend_before_log.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_cab2_tmp.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cab2_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cab\cab_c2_views.json" "D:\do328_work\review\cab2" after > "D:\do328_work\cab2\_rend_after_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cab2" "C:\dev\do328jet\blender\review\_jpg\cab2" 0.75 > "D:\do328_work\cab2\_jpg_log.txt" 2>&1
echo done > "D:\do328_work\cab2\_chain_done.txt"

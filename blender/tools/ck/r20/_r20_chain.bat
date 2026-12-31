@echo off
if not exist "D:\do328_work\r20" mkdir "D:\do328_work\r20"
if not exist "D:\do328_work\review\r20" mkdir "D:\do328_work\review\r20"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\r20\_r20_svcdoor_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" "D:\do328_work\r20\_r20_build_result.json" 0.10 > "D:\do328_work\r20\log_build.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r20\r20_views.json" "D:\do328_work\review\r20" before > "D:\do328_work\r20\log_before.txt" 2>&1
if exist "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r20_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\r20\r20_views.json" "D:\do328_work\review\r20" after > "D:\do328_work\r20\log_after.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\r20" "C:\dev\do328jet\blender\review\_jpg\r20" 0.75 > "D:\do328_work\r20\log_jpg.txt" 2>&1
echo done > "D:\do328_work\r20\_chain_done.txt"

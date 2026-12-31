@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_cab2_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_cab_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\cab\cab_c2_ref.json" "D:\do328_work\review\cab2" ref > "D:\do328_work\cab2\_rend_ref_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\cab2" "C:\dev\do328jet\blender\review\_jpg\cab2" 0.75 ref > "D:\do328_work\cab2\_jpg_ref_log.txt" 2>&1
echo done > "D:\do328_work\cab2\_ref_done.txt"

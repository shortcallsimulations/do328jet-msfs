@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\pm\_r13b_apply_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_r13b_tmp.blend" "C:\dev\do328jet\blender\tools\ck\pm\r13b_data.json" > "C:\dev\do328jet\blender\tools\ck\pm\_r13b_apply.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_r13b_apply_done.txt"

"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r13b_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b9.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b9.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_r13b_all_done.txt"

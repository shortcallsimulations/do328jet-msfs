@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_r13c_tmp.blend" "C:\dev\do328jet\blender\tools\ck\pm\r13c_data.json" > "C:\dev\do328jet\blender\tools\ck\pm\_r13c_apply.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r13c_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b12.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b12.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_r13c_all_done.txt"

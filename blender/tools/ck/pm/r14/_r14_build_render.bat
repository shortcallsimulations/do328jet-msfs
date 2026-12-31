@echo off
echo started > "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_r14_tmp.blend" "C:\dev\do328jet\blender\tools\ck\pm\r14\r14_data.json" > "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_apply.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r14_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_check_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_check.json" > "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_check.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r14_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r14\pm_b14.json" > "C:\dev\do328jet\blender\tools\ck\pm\r14\_pm_b14.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r14\_r14_all_done.txt"

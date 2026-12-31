@echo off
echo start > "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply_started.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply.py" -- apply_bg "C:\dev\do328jet_model\DO328JET_Exterior_r13_tmp.blend" "C:\dev\do328jet\blender\tools\ck\pm\r13_data.json" > "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_r13_apply_done.txt"

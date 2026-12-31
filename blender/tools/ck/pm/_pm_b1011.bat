@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_r13b_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b10.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b10.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\pm_b11.json" > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b11.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\_pm_b1011_done.txt"

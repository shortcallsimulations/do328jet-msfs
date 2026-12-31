@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\pm\_pm_rend_bg.py" -- "C:\dev\do328jet\blender\tools\ck\pm\r15\pm_pads_a.json" > "C:\dev\do328jet\blender\tools\ck\pm\r15\_pm_pads_a.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\pm\r15\_pads_a_done.txt"

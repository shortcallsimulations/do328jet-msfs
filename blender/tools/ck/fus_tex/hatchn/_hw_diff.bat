@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hw_diff.py" -- "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\diff_main.json" > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hw_diff_main.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_hw_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hw_diff.py" -- "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\diff_copy.json" > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hw_diff_copy.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hw_diff_done.txt"

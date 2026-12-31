@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_hw3_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_uvdump.py" -- "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\uv_hw3" > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_uvdump_hw3.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_hw4_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_uvdump.py" -- "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\uv_hw4" > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_uvdump_hw4.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_uvdump_done.txt"

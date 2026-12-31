@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_bake_detail_dump.py" -- "C:\dev\do328jet\blender\tex\fus_e7cf\bake_detail.npz" > "C:\dev\do328jet\blender\tools\ck\fus_tex\_bake_detail_dump.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\_bake_detail_dump_done.txt"

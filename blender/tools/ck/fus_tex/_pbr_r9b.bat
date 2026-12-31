@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_pbr_view.py" -- "C:\dev\do328jet_tex\export\_preview_fus_r9b" "C:\dev\do328jet\blender\review\fus_pbr" r9b all > "C:\dev\do328jet\blender\tools\ck\fus_tex\_pbr_r9b.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\_pbr_r9b_done.txt"

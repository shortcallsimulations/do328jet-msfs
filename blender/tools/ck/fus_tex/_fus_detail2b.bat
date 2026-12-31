@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_detail_fbx.py" -- "C:\dev\do328jet_tex\meshes\FUS_DETAIL_hw_v2b.fbx" > "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_detail2b.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_detail2b_done.txt"

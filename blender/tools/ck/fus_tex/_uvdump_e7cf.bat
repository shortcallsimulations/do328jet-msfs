@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\skin\_fus_uvdump.py" -- "C:\dev\do328jet\blender\tex\fus_e7cf\fus_uvdump.npz" > "C:\dev\do328jet\blender\tools\ck\fus_tex\_uvdump_e7cf.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\_uvdump_e7cf_done.txt"

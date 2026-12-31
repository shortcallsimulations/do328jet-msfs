@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\wtn\_wtn_occ_dump.py" -- "C:\dev\do328jet\blender\tex\wtn_e7cf\wtn_occ.npz" > "C:\dev\do328jet\blender\tools\wtn\_wtn_occ_dump.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\wtn\_wtn_occ_dump_done.txt"

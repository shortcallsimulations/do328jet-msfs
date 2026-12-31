@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_hw2_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_view.py" -- maps,maps-ng,mesh "C:\dev\do328jet\blender\review\hatchn" after2 "maps=C:\dev\do328jet_tex\export\_preview_fus_skin_r5hw2" > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_after2.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_after2_done.txt"

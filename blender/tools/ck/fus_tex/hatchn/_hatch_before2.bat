@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_view.py" -- mesh-ng,nrm-ng,maps-ng,maps "C:\dev\do328jet\blender\review\hatchn" before2 > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_before2.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_before2_done.txt"

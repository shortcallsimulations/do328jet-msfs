@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_view.py" -- mesh,nrm,maps "C:\dev\do328jet\blender\review\hatchn" before > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_before.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\fus_tex\hatchn\_hatch_before_done.txt"

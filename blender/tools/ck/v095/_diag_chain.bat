@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior_lift_new.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v095\ltx_gapdiag_bg.py" -- "C:\dev\do328jet\blender\tools\ck\v095\_gapdiag_lift.json" > "C:\dev\do328jet\blender\tools\ck\v095\_gapdiag.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v095\_diag_done.txt"

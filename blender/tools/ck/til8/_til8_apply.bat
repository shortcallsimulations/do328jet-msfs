@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\til8\tiller_r8_bg.py" -- "C:\dev\do328jet\blender\tools\ck\til8\tiller_r8.json" "C:\dev\do328jet_model\DO328JET_Exterior_til8_new.blend" > "C:\dev\do328jet\blender\tools\ck\til8\_til8_apply.log" 2>&1

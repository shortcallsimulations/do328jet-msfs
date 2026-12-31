@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\til8\_obj_xform_bg.py" -- "C:\dev\do328jet\blender\tools\ck\til8\spec_tiller90.json" "C:\dev\do328jet_model\DO328JET_Exterior_tiller90_new.blend" > "C:\dev\do328jet\blender\tools\ck\til8\_run_tiller90.log" 2>&1

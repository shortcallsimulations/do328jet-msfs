@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\ltx\_ltx_dump.py" -- "C:\dev\do328jet\blender\tools\ck\ltx\cap_dump.npz" "@C:\dev\do328jet\blender\tools\ck\ltx\cap_roots.json" "M_OH_LegW,M_OH_LegA,M_OH_LegG,M_OH_LegR,M_OH_LegB,M_OH_FireLeg,M_OH_LitW,M_OH_LitG,M_OH_LitA,M_OH_LitB,M_OH_LitR" > "C:\dev\do328jet\blender\tools\ck\ltx\_cap_dump.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\ltx\_cap_dump_done.txt"

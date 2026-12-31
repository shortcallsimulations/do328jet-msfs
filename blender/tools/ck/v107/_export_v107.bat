@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_pbr_view.py" -- "C:\dev\do328jet_tex\export\_mix_fus_r1_check" "C:\dev\do328jet\blender\review\fus_pbr" mx skin_close_L,fairing_close_L,window_close_L,nose_L,door_main_L,apu_L > "C:\dev\do328jet\blender\tools\ck\v107\_pbr_mx.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v107\_pbr_mx_done.txt"
if not exist "C:\dev\do328jet\blender\_export_v107" mkdir "C:\dev\do328jet\blender\_export_v107"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\bc\_b_export_bg.py" -- "C:\dev\do328jet\blender\_export_v107" "C:\dev\do328jet\blender\tools\ck\v107\_export_v107_result.json" > "C:\dev\do328jet\blender\_export_v107\_log.txt" 2>&1
echo done > "C:\dev\do328jet\blender\_export_v107\DONE.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\v107\_v107_check_final.py" > "C:\dev\do328jet\blender\tools\ck\v107\_check_final.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\ck\v107\_check_final_done.txt"

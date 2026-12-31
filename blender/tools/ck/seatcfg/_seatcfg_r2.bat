@echo off
if not exist "D:\do328_work\review\seatcfg\r2" mkdir "D:\do328_work\review\seatcfg\r2"
if not exist "D:\do328_work\seatcfg" mkdir "D:\do328_work\seatcfg"
if exist "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" del "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_build.py" -- "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" "D:\do328_work\seatcfg\_seatcfg_build_r2.json" > "D:\do328_work\seatcfg\_build_r2_log.txt" 2>&1
if not exist "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" goto fin
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_rend.py" -- "C:\dev\do328jet\blender\tools\ck\seatcfg\cab_seatcfg_views.json" "D:\do328_work\review\seatcfg\r2" L31 > "D:\do328_work\seatcfg\_rend_r2_L31_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_rend.py" -- "C:\dev\do328jet\blender\tools\ck\seatcfg\cab_seatcfg_views.json" "D:\do328_work\review\seatcfg\r2" L30 > "D:\do328_work\seatcfg\_rend_r2_L30_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_rend.py" -- "C:\dev\do328jet\blender\tools\ck\seatcfg\cab_seatcfg_views.json" "D:\do328_work\review\seatcfg\r2" L32 > "D:\do328_work\seatcfg\_rend_r2_L32_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_rend.py" -- "C:\dev\do328jet\blender\tools\ck\seatcfg\cab_seatcfg_views.json" "D:\do328_work\review\seatcfg\r2" before > "D:\do328_work\seatcfg\_rend_r2_before_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python "C:\dev\do328jet\blender\tools\ck\cab\_jpg_copy.py" -- "D:\do328_work\review\seatcfg\r2" "C:\dev\do328jet\blender\review\_jpg\seatcfg\r2" 1.0 > "D:\do328_work\seatcfg\_jpg_r2_log.txt" 2>&1
:fin
echo done > "D:\do328_work\seatcfg\_r2_done.txt"

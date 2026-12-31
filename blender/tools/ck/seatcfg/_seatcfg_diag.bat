@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_seatcfg_tmp.blend" --factory-startup --python "C:\dev\do328jet\blender\tools\ck\seatcfg\_seatcfg_diag.py" -- "D:\do328_work\seatcfg\_diag.json" > "D:\do328_work\seatcfg\_diag_log.txt" 2>&1

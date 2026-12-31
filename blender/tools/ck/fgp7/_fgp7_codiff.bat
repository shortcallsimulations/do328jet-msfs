@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v087.blend" --python "%~dp0_fgp7_codiff.py" -- dump "%~dp0_codiff_dump_pre.json" > "%~dp0_codiff_log.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "%~dp0_fgp7_codiff.py" -- cmp "C:\dev\do328jet_model\backups\DO328JET_Exterior_pre_v087.blend" "%~dp0_codiff_dump_pre.json" "%~dp0_codiff_result.json" >> "%~dp0_codiff_log.txt" 2>&1

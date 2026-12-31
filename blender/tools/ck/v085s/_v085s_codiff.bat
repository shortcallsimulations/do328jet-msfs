@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\v085s\DO328JET_review_v085s_r2.blend" --python "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_codiff.py" -- dump "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_rev_mats.json"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "<DO328 Jet folder>\Model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_codiff.py" -- cmp "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_rev_mats.json" "C:\dev\do328jet\blender\tools\ck\v085s\_v085s_codiff.json"
echo CODIFF_CHAIN_DONE

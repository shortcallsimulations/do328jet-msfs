@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083_build_b.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083_rend_b.py" -- "C:\dev\do328jet\blender\review\pbq\v083b" v083
echo CHAIN_DONE

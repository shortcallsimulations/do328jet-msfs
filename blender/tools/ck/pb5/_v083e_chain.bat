@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083e.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083e_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083e.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083e_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083e" v083e
echo CHAIN_DONE

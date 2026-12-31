@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083f.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083f_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083f.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083f_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083f" v083f
echo CHAIN_DONE

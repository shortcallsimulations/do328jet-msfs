@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083c.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083c_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083c.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083c_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083c" v083c
echo CHAIN_DONE

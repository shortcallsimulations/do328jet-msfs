@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083d.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083d_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083d.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083d_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083d" v083d
echo CHAIN_DONE

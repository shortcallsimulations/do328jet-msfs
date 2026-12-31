@echo off
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083_build.py"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet\blender\review\pbq\DO328JET_review_v083.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083" v083
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "<DO328 Jet folder>\Model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\ck\pb5\_v083_rend.py" -- "C:\dev\do328jet\blender\review\pbq\v083" v082 close_aft,close_in,close_out
echo CHAIN_DONE

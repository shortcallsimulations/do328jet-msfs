@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\v084n\DO328JET_review_v084n.blend
set T=C:\dev\do328jet\blender\tools\ck\v084n
%B% -b %R% --python %T%\_v084n_rend_r2.py -- C:\dev\do328jet\blender\review\v084n\pre pre oh_overview
%B% -b %R% --python %T%\_v084n_build_r3.py
%B% -b %R% --python %T%\_v084n_rend_r2.py -- C:\dev\do328jet\blender\review\v084n\post post
echo CHAIN_DONE

@echo off
set B="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
set R=C:\dev\do328jet\blender\review\du_uv\DO328JET_review_du_uv.blend
set T=C:\dev\do328jet\blender\tools\ck\du_uv
%B% -b %R% --python %T%\_du_uv_build.py
%B% -b %R% --python %T%\_du_uv_rend.py -- C:\dev\do328jet\blender\review\du_uv\rend
echo CHAIN_DONE

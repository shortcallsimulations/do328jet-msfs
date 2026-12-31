@echo off
if not exist "C:\dev\do328jet_tex\meshes\wtn_189b" mkdir "C:\dev\do328jet_tex\meshes\wtn_189b"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\wtn\_wtn_painter_fbx.py" -- "C:\dev\do328jet_tex\meshes\wtn_189b" WINGS TAIL NACELLES > "C:\dev\do328jet\blender\tools\wtn\_fbx.log" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "C:\dev\do328jet_model\DO328JET_Exterior.blend" --python "C:\dev\do328jet\blender\tools\wtn\_wtn_occluders_fbx.py" -- "C:\dev\do328jet_tex\meshes\wtn_189b" WINGS TAIL NACELLES > "C:\dev\do328jet\blender\tools\wtn\_occ.log" 2>&1
echo done > "C:\dev\do328jet\blender\tools\wtn\_fbx_done.txt"

@echo off
if not exist "D:\do328_work\r21\fbx" mkdir "D:\do328_work\r21\fbx"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" --python "C:\dev\do328jet\blender\tools\skin\_fus_uvdump.py" -- "D:\do328_work\r21\fus_uvdump_r21b.npz" > "D:\do328_work\r21\log_uvdump.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_fus_painter_fbx.py" -- "D:\do328_work\r21\fbx" > "D:\do328_work\r21\log_fbx.txt" 2>&1
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_r21b_tmp.blend" --python "C:\dev\do328jet\blender\tools\ck\fus_tex\_ext_occluders_fbx.py" -- "D:\do328_work\r21\fbx\EXT_OCCLUDERS_r21.fbx" > "D:\do328_work\r21\log_occ.txt" 2>&1
echo done > "D:\do328_work\r21\_fbx_done.txt"

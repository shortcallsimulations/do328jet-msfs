@echo off
if exist "D:\do328_work\v128\_dump2_done.txt" del "D:\do328_work\v128\_dump2_done.txt"
"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b "D:\do328_work\blend\DO328JET_Exterior_v128_new.blend" --python "C:\dev\do328jet\blender\tools\ck\v124f7\_dump_eval.py" -- "C:\dev\do328jet\_stage\v128\foot_objs.npz" "CKPT_APost_L,CKPT_WinSill_L,CKPT_GSEnd3_L,CKPT_GSCloseout_L,CKPT_SidePanel_L,CKPT_Liner,CKPT_WinSillDeco_L,CKPT_PostFootCap_L,CKPT_APost_L_Cards,CKPT_WFSideWinSeal_L,CKPT_WFSideWin_L,CKPT_WFWindshield_L,CKPT_WFWindshieldSeal_L,CKPT_Seal_Windshield_L,CKPT_GS_Soffit,CKPT_Glareshield,CKPT_PanelWing_L,CKPT_WingLower_L,CKPT_StowDoor_L,CKPT_DocAlcove" > "D:\do328_work\v128\log_dump2.txt" 2>&1
echo done > "D:\do328_work\v128\_dump2_done.txt"

#!/bin/bash
# v1.46.1 rev G: frame r7g = r7z + the frame plate carried on down to the panel where the light deflector sits (ZBR lower edge, placed so
# it shows at the panel patch face, meeting the panel wing top at |BL| ~0.70; W_CAP 0.735, W_EXT_TOP 2.780; wall clip wsdf_r4 = r3 with the
# frame region unclipped).  the author: "it should match the shape of the rest of the framing - imagine it's what's behind the light shield".
# + lip shell + liner add-back + v1.46 stow walls trimmed at |BL| 0.725 + navy fill behind + moulding islands dropped
set -e
export ZBR='[[0.3,2.8],[0.494,2.8],[0.5,2.786],[0.52,2.774],[0.551,2.767],[0.558,2.766],[0.58,2.757],[0.61,2.745],[0.64,2.7358],[0.67,2.7168],[0.694,2.6929],[0.725,2.6536],[0.75,2.634],[0.78,2.6098],[0.8,2.5948]]'
S=/tmp/claude-0/sim146; M=${1:-/mnt/user-data/uploads/do328jet/_stage/v1461/mould7g_h3_d10.npz}
cd /home/claude/do328/sq149
FLAT_AX1=0.735 python3 flatten.py $M $S/mould7g_d10_flat.npz 0.010 0.0
python3 mkpre.py $S/mould7g_d10_flat.npz $S/d_f_in.npz
cd /home/claude/do328/sq148 && SHELL_SMOOTH=1 python3 gsend_v6.py $S/d_f_in.npz $S/d_f_v6.npz > $S/f_gsend_g.log 2>&1
rm -f $S/d_f_in.npz $S/d_f_in.npz.json
cd /home/claude/do328/sq149
python3 mkd.py $S/d_f_v6.npz $S/d_f_a.npz --add $S/f_lin3_add2.npz > /dev/null
python3 stow_restore.py $S/d_f_a.npz $S/d_dep146.npz $S/d_f_b.npz
python3 stow_tip.py $S/d_f_b.npz $S/d_f_c.npz 0.725
python3 navyfill.py $S/d_f_c.npz $S/d_f_d.npz 0.725
python3 finfix.py $S/d_f_d.npz $S/d_v1461_G.npz none
rm -f $S/d_f_v6.npz* $S/d_f_a.npz* $S/d_f_b.npz* $S/d_f_c.npz* $S/d_f_d.npz*
echo FINAL_G_DONE

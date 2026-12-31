# DO328JET EFB - writes Efb.css (v1.93e: + D-DIN font faces and the ELEC schematic styles .esc-*): the iPad shell + apps in light and dark (no CSS variables: Coherent GT), and the legacy 328 SYSTEMS
# page styles scoped under .sys.  Run: python3 efb_css.py  (from sys/ts/src/html).  Colours follow the iPad's system palette.
import re, os
LIGHT = dict(bg='#F2F2F7', card='#FFFFFF', fill='#E5E5EA', fill2='#F2F2F7', label='#000000', label2='#6C6C70', label3='#AEAEB2', sep='#D1D1D6',
             tint='#007AFF', tintbg='rgba(0,122,255,0.12)', green='#34C759', red='#FF3B30', orange='#FF9500', navbg='#F2F2F7',
             kb='#D1D4DA', key='#FFFFFF', key2='#ABB0BA', keyt='#000000', sh='rgba(0,0,0,0.10)', segbg='#E3E3E8', segon='#FFFFFF',
             wdg='rgba(255,255,255,0.88)', wdgt='#000000', wdgt2='#6C6C70', dock='rgba(255,255,255,0.30)', sbt='#000000', alert='#F2F2F2',
             swoff='#E9E9EB', hind='#000000', walldim='rgba(0,0,0,0)', press='#E5E5EA',
             cardA='rgba(255,255,255,0.88)', amberbg='rgba(255,149,0,0.12)', redbg='rgba(255,59,48,0.10)', greenbg='rgba(52,199,89,0.14)', cyan='#32ADE6', amber='#FF9500', ambert='#C93400', yel='#9A7400', yelbg='rgba(255,204,0,0.20)')
DARK = dict(bg='#000000', card='#1C1C1E', fill='#2C2C2E', fill2='#161618', label='#FFFFFF', label2='#98989F', label3='#5A5A5F', sep='#38383A',
            tint='#0A84FF', tintbg='rgba(10,132,255,0.18)', green='#30D158', red='#FF453A', orange='#FF9F0A', navbg='#000000',
            kb='#2B2B2D', key='#6B6B6E', key2='#464649', keyt='#FFFFFF', sh='rgba(0,0,0,0.45)', segbg='#1F1F22', segon='#636366',
            wdg='rgba(30,30,32,0.86)', wdgt='#FFFFFF', wdgt2='#98989F', dock='rgba(60,60,66,0.45)', sbt='#FFFFFF', alert='#2C2C2E',
            swoff='#39393D', hind='#FFFFFF', walldim='rgba(0,0,0,0.30)', press='#2C2C2E',
            cardA='rgba(28,28,30,0.86)', amberbg='rgba(255,159,10,0.16)', redbg='rgba(255,69,58,0.16)', greenbg='rgba(48,209,88,0.16)', cyan='#64D2FF', amber='#FF9F0A', ambert='#FFB340', yel='#FFD60A', yelbg='rgba(255,214,10,0.18)')
F = {'R': "'D328R', 'Inter', Roboto, Arial, sans-serif", 'M': "'D328M', 'Inter', Roboto, Arial, sans-serif",
     'SB': "'D328SB', 'Inter', Roboto, Arial, sans-serif", 'B': "'D328B', 'Inter', Roboto, Arial, sans-serif"}

THEMED = r"""
.ipad { background: $bg; color: $label; }
.wall-dim { background: $walldim; }
.ipad.in-app .sbar { color: $sbt; }
.ipad.in-app .hind-bar { background: $hind; }
.ipad.app-dark .sbar { color: #FFFFFF; }
.ipad.app-dark .hind-bar { background: #FFFFFF; }
.dock { background: $dock; }
.appv { background: $bg; }
.navbar { background: $navbg; }
.nav-btn { color: $tint; }
.nav-title, .ltitle, .row-l, .stat-v, .empty-t, .sheet-title, .al-t, .ls-c, .ap-t, .hero-x, .mono { color: $label; }
.list-h, .list-foot, .row-sub, .row-v, .stat-l, .empty-m, .ls-r.head .ls-c, .acct-s, .al-m { color: $label2; }
.chev { color: $label3; }
.list, .stat, .mono, .chk, .loadsheet, .wdg-solid { background: $card; }
.list .row + .row, .list .row + .quick { border-top: 1px solid $sep; }
.row.tap.press, .icon.press .icon-sq { background-color: $press; }
.row.sel { background: $tint; }
.stepper { background: $fill; }
.st-b { color: $label; }
.st-sep { background: $sep; }
.switch { background: $swoff; }
.pf-card { background: $card; }
.pf-tl, .pf-tu, .pf-sub, .pf-note { color: $label2; }
.pf-tv { color: $cyan; }
.pf-t + .pf-t { border-left: 1px solid $sep; }
.pf-bar { background: $fill; }
.pf-bar-f { background: $green; }
.pf-bar-f.tight { background: $orange; }
.pf-bar-f.lim { background: $red; }
.pf-flag { background: $amberbg; color: $ambert; }
.pf-flag.red { background: $redbg; color: $red; }
.pf-flag.ok { background: $greenbg; color: $green; }
.switch.on { background: $green; }
.seg { background: $segbg; }
.seg-i { color: $label; }
.seg-i.on { background: $segon; box-shadow: 0 2px 6px $sh; }
.btn.filled { background: $tint; color: #FFFFFF; }
.btn.tinted { background: $tintbg; color: $tint; }
.btn.tinted.red { color: $red; }
.acct { color: $tint; }
.banner { background: $card; box-shadow: 0 10px 30px $sh; }
.bn-h { color: $label; } .bn-m { color: $label2; }
.sheet { background: $bg; }
.alert { background: $alert; }
.al-btns { border-top: 1px solid $sep; }
.al-btn { color: $tint; }
.al-btn + .al-btn { border-left: 1px solid $sep; }
.al-btns.col .al-btn + .al-btn { border-left: none; border-top: 1px solid $sep; }
.al-btn.red { color: $red; }
.kb { background: $kb; }
.kb-k { background: $key; color: $keyt; }
.kb-k.sp { background: $key2; }
.kb-k.sp.lit { background: $key; }
.tf { background: $fill2; color: $label; }
.caret { background: $tint; }
.wdg { background: $wdg; color: $wdgt; }
.wdg-sub, .wdg-cl, .clk-sub, .wdg-app { color: $wdgt2; }
.ls-r { border-bottom: 1px solid $sep; }
.ls-c.red, .row-v.red { color: $red; }
.chk.ok .dot { background: $green; } .chk.bad .dot { background: $red; }
.chk { color: $label; }
.seat { border-color: $label3; color: $label3; }
.seat.on { background: $tint; border-color: $tint; color: #FFFFFF; }
.seat.crew { background: $fill; color: $label2; }
.seat.crew.on { background: $orange; color: #FFFFFF; }
.cab-hull { border-color: $label3; background: $fill2; }
.cab-hold { border-color: $label3; color: $label2; }
.cab-aisle { background: $card; }
.side { background: $bg; border-right: 1px solid $sep; }
.radio { border-color: $label3; }
.radio.on { background: $tint; border-color: $tint; }
.ap-prev { border-color: $sep; }
.hslider { background: $fill; }
.hs-fill { background: $tint; }
.small-sun, .big-sun { color: $label2; }
.ld-st.ok { color: $green; } .ld-st.bad { color: $red; }
.row-ico.t-plain { background: $fill; }
/* QRH */
.sfield { background: $segbg; }
.s-ico, .s-txt.ph { color: $label2; }
.s-txt { color: $label; }
.qs-hint { color: $label2; }
.qs-reset .row-l { color: $red; }
.qdot.lW { background: $red; } .qdot.lC { background: $amber; } .qdot.lS { background: $cyan; }
.qst-ok { color: $green; } .qst-n { color: $label2; }
.qh-k, .qh-s, .qh-all, .qh-mode, .qprog-t { color: $label2; }
.qh-t { color: $label; }
.cas-chip.lW { color: $red; border-color: $red; } .cas-chip.lC { color: $ambert; border-color: $amber; } .cas-chip.lS { color: $cyan; border-color: $cyan; }
.cas-chip.lW.live { background: $red; color: #FFFFFF; } .cas-chip.lC.live { background: $amber; color: #000000; } .cas-chip.lS.live { background: $cyan; color: #000000; }
.qprog-bar { background: $fill; } .qprog-fill { background: $tint; } .qprog-fill.ok { background: $green; }
.qbody { background: $card; }
.qs-step + .qs-step { border-top: 1px solid $sep; }
.q-n, .q-who { color: $label2; }
.q-c { color: $label; } .q-r { color: $label; }
.q-lead { border-bottom-color: $label3; }
.q-box { border-color: $label3; }
.qs-step.done .q-box { background: $green; border-color: $green; color: #FFFFFF; }
.qs-step.done .q-c { color: $label2; } .qs-step.done .q-r { color: $green; }
.qs-step.cur { background: $tintbg; box-shadow: inset 4px 0 0 $tint; }
.qs-cond { background: $fill2; }
.q-ct { color: $label; }
.q-radio { border-color: $label3; }
.qs-cond.on { background: $tintbg; } .qs-cond.on .q-ct { color: $tint; }
.qs-cond.on .q-radio { background: $tint; border-color: $tint; box-shadow: inset 0 0 0 3px $card; }
.qs-cond.cur { box-shadow: 0 0 0 2px $tint; }
.q-na { background: $fill; color: $label2; } .q-na.set { background: $label2; color: $card; }
.qs-i { color: $label2; }
.qs-note { background: $fill2; border-left-color: $label3; }
.qn-k { color: $label2; } .qn-t { color: $label; }
.qs-note.k { background: $amberbg; border-left-color: $amber; } .qs-note.k .qn-k { color: $ambert; }
.qs-note.w { background: $redbg; border-left-color: $red; } .qs-note.w .qn-k { color: $red; }
.qe-l { background: $sep; } .qe-t { color: $label3; }
.qs-link { background: $tintbg; color: $tint; }
.qt-t { color: $label2; }
.qt { border-color: $sep; }
.qt-r + .qt-r { border-top: 1px solid $sep; }
.qt-c + .qt-c { border-left: 1px solid $sep; }
.qt-r.h, .qt-r.sec { background: $fill2; }
.qt-r.h .qt-c { color: $label2; } .qt-c { color: $label; }
.qdone { background: $greenbg; } .qdone-t { color: $label; }
.qdone-i { background: $green; }
.bn-app { color: $label2; }
.row.sel .qst-n, .row.sel .qst-ok { color: #FFFFFF; }
/* Failures */
.fdot { background: $fill; } .fdot.red { background: $red; } .fdot.orange { background: $amber; }
.fst.red { color: $red; } .fst.orange { color: $ambert; }
.btn.tinted.fix { color: $green; background: $greenbg; }
.fchip { background: $fill; color: $label; } .fchip.on { background: $tint; color: #FFFFFF; }
.row-v.badge.red { background: $red; color: #FFFFFF; } .row-v.badge.orange { background: $amber; color: #FFFFFF; }
.row.sel .row-v.small { color: #FFFFFF; }
.row.sel .row-sub { color: rgba(255,255,255,0.82); }
/* Ground (GSX) */
.gs-tile { background: $card; }
.gs-ic { color: #FFFFFF; }
.gs-tile.avail .gs-ic { background: $tint; } .gs-tile.avail .gs-chip { color: $tint; background: $tintbg; }
.gs-tile.active .gs-ic { background: $orange; } .gs-tile.active .gs-chip { color: $ambert; background: $amberbg; }
.gs-tile.done .gs-ic { background: $green; } .gs-tile.done .gs-chip { color: $green; background: $greenbg; }
.gs-tile.waiting .gs-ic { background: #FFCC00; } .gs-tile.waiting .gs-chip { color: $yel; background: $yelbg; }
.gs-tile.off .gs-ic { background: $label3; } .gs-tile.off .gs-chip { color: $label2; background: $fill; }
.gs-tile.off .gs-name { color: $label2; }
.gs-name, .gs-mh-t, .gs-boot-t, .gs-msg-t { color: $label; }
.gs-sub, .gs-where, .gs-bar-l, .gs-mh-s { color: $label2; }
.gs-bar { background: $fill; } .gs-bar-f { background: $orange; } .gs-tile.done .gs-bar-f, .gs-boot .gs-bar-f { background: $tint; }
.list .gs-bar-f { background: $tint; }
.gs-msg { background: $tintbg; } .gs-msg .ico { color: $tint; }
.gs-boot, .gs-mh { background: $card; }
.gs-key { background: $fill; color: $label2; }
.gs-opt.dis .row-l { color: $label3; }
.row-v.orange { color: $ambert; } .row-v.green { color: $green; }
/* v1.84 aircraft map (Ground servicing points, Failures systems) */
.acp-card, .gs-loc, .gs-off { background: $card; }
.acp-dot { background: $card; color: $label2; box-shadow: 0 0 0 1.5px $sep, 0 2px 5px $sh; }
.acp-pin.p-blue .acp-dot { background: $tint; color: #FFFFFF; box-shadow: 0 2px 5px $sh; }
.acp-pin.p-orange .acp-dot { background: $orange; color: #FFFFFF; box-shadow: 0 2px 5px $sh; }
.acp-pin.p-yellow .acp-dot { background: #FFCC00; color: #3D3000; box-shadow: 0 2px 5px $sh; }
.acp-pin.p-green .acp-dot { background: $green; color: #FFFFFF; box-shadow: 0 2px 5px $sh; }
.acp-pin.p-red .acp-dot { background: $red; color: #FFFFFF; box-shadow: 0 2px 5px $sh; }
.acp-pin.p-off .acp-dot { background: $fill; color: $label3; box-shadow: none; }
.acp-pin.sel .acp-dot { box-shadow: 0 0 0 3px $card, 0 0 0 5.5px $tint; }
.acp-pill { background: $cardA; }
.acp-lab { color: $label; } .acp-pin.p-off .acp-lab { color: $label2; } .acp-pin.sel .acp-lab { color: $tint; }
.acp-sub { color: $label2; }
.acp-pin.p-blue .acp-sub { color: $tint; } .acp-pin.p-orange .acp-sub { color: $ambert; } .acp-pin.p-yellow .acp-sub { color: $yel; }
.acp-pin.p-green .acp-sub { color: $green; } .acp-pin.p-red .acp-sub { color: $red; }
.acp-badge { background: $red; color: #FFFFFF; box-shadow: 0 0 0 2px $card; }
.acp-badge.orange { background: $amber; }
.acp-legend { color: $label2; }
.acp-ld { background: $card; box-shadow: inset 0 0 0 1.5px $label3; }
.acp-ld.p-blue { background: $tint; box-shadow: none; } .acp-ld.p-orange { background: $orange; box-shadow: none; } .acp-ld.p-yellow { background: #FFCC00; box-shadow: none; }
.acp-ld.p-green { background: $green; box-shadow: none; } .acp-ld.p-red { background: $red; box-shadow: none; } .acp-ld.p-off { background: $fill; box-shadow: none; }
.gs-loc-ic { background: $fill; color: $label2; }
.gs-loc.p-blue .gs-loc-ic { background: $tint; color: #FFFFFF; } .gs-loc.p-orange .gs-loc-ic { background: $orange; color: #FFFFFF; }
.gs-loc.p-yellow .gs-loc-ic { background: #FFCC00; color: #3D3000; } .gs-loc.p-green .gs-loc-ic { background: $green; color: #FFFFFF; }
.gs-loc-t, .gs-off-t { color: $label; } .gs-loc-s, .gs-off-m { color: $label2; }
.gs-loc.p-blue .gs-loc-s { color: $tint; } .gs-loc.p-orange .gs-loc-s { color: $ambert; } .gs-loc.p-yellow .gs-loc-s { color: $yel; } .gs-loc.p-green .gs-loc-s { color: $green; }
.gs-svc.avail .gs-sic { background: $tint; } .gs-svc.avail .gs-chip { color: $tint; background: $tintbg; }
.gs-svc.active .gs-sic { background: $orange; } .gs-svc.active .gs-chip { color: $ambert; background: $amberbg; }
.gs-svc.done .gs-sic { background: $green; } .gs-svc.done .gs-chip { color: $green; background: $greenbg; }
.gs-svc.waiting .gs-sic { background: #FFCC00; } .gs-svc.waiting .gs-chip { color: $yel; background: $yelbg; }
.gs-svc.off .gs-sic { background: $label3; } .gs-svc.off .gs-chip { color: $label2; background: $fill; } .gs-svc.off .row-l { color: $label2; }
.row.gs-dim .row-l { color: $label2; }
.fo-stat { background: $card; } .fo-n { color: $label3; } .fo-l { color: $label2; }
.fo-stat.red.on .fo-n { color: $red; } .fo-stat.orange.on .fo-n { color: $ambert; } .fo-stat.indigo.on .fo-n { color: $tint; }
/* v1.31 Cabin app */
.cab-sub { color: $label2; }
.seat.rdg { background: #FFD60A; border-color: #D9B300; color: #3D3000; }
.seat.call { border-color: $orange; box-shadow: 0 0 0 3px $amberbg; }
.seat.rdg.call { border-color: $orange; }
.seat.off { opacity: 0.45; }
.cab-lav { border-color: $label3; color: $label2; }
.cab-lav.occ { background: $amberbg; color: $ambert; }
.cab-lav.call { border-color: $orange; color: $ambert; }
.cab-legend { color: $label2; }
.info-lamp { background: $fill; color: $label3; }
.info-lamp.on { background: #F5F1E4; color: #15161A; box-shadow: 0 0 8px rgba(255,246,214,0.5); }

"""

STATIC = r"""
@font-face { font-family: 'D328R'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D328-R.ttf'); }
@font-face { font-family: 'D328M'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D328-M.ttf'); }
@font-face { font-family: 'D328SB'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D328-SB.ttf'); }
@font-face { font-family: 'D328B'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D328-B.ttf'); }
@font-face { font-family: 'D328DINB'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D-DIN-Bold.ttf'); }
@font-face { font-family: 'D328DINR'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D-DIN.ttf'); }
@font-face { font-family: 'D328DINC'; src: url('/Pages/VCockpit/Instruments/DO328/EFB/fonts/D-DINCondensed-Bold.ttf'); }
.sys .page.esc-page { padding: 0; }
.esc { position: relative; width: 744px; background: #14161A; padding-bottom: 14px; }
.esc-wrap { position: relative; width: 744px; height: 770px; }
.esc-wrap svg { position: absolute; left: 0; top: 0; }
.esc-flows { position: absolute; left: 0; top: 0; width: 744px; height: 770px; pointer-events: none; }
.esc-fg { position: absolute; left: 0; top: 0; }
.esc-fw { position: absolute; width: 5px; height: 5px; border-top: 2px solid rgba(0,0,0,0.62); border-right: 2px solid rgba(0,0,0,0.62); opacity: 0.15; animation: escfw 1.2s linear infinite; }
.esc-fw.b { width: 7px; height: 7px; }
@keyframes escfw { 0% { opacity: 0.15; } 25% { opacity: 1; } 55% { opacity: 0.15; } 100% { opacity: 0.15; } }
.esc-hit { position: absolute; }
.esc-card { position: relative; margin: 0 12px; background: #20242A; border: 1px solid #3A404A; border-radius: 16px; padding: 14px 16px 16px; min-height: 104px; }
.esc-ct { font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 20px; color: #FFFFFF; padding-right: 150px; }
.esc-cs { font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 16px; color: #34C759; margin-top: 3px; }
.esc-cl { font-family: 'D328DINR', 'D328R', Arial, sans-serif; font-size: 16px; color: #C9CDD2; margin-top: 7px; line-height: 21px; }
.esc-cb { position: absolute; right: 14px; top: 12px; background: #2E333B; border-radius: 16px; padding: 7px 15px; font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 15px; color: #FFFFFF; }
.esc-cbs { position: absolute; left: 8px; top: 6px; width: 728px; background: #20242A; border: 1px solid #3A404A; border-radius: 18px; padding: 16px 18px; box-sizing: border-box; box-shadow: 0 8px 30px rgba(0,0,0,0.6); z-index: 5; }
.esc-cbh { display: flex; justify-content: space-between; align-items: flex-start; }
.esc-cbt { font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 23px; color: #FFFFFF; }
.esc-cbst { font-family: 'D328DINR', 'D328R', Arial, sans-serif; font-size: 14px; color: #9AA0A6; margin-top: 3px; }
.esc-cbx { width: 36px; height: 36px; border-radius: 18px; background: #2E333B; color: #C9CDD2; text-align: center; line-height: 36px; font-size: 17px; }
.esc-cbr { font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 12px; color: #6C737D; letter-spacing: 1px; margin: 12px 0 6px; }
.esc-cbg { display: flex; flex-wrap: wrap; }
.esc-cbtile { width: 70px; height: 58px; margin: 0 6px 6px 0; background: #2A2F36; border: 1px solid #3A404A; border-radius: 8px; box-sizing: border-box; position: relative; }
.esc-cbtile.out { background: #3A2E10; border: 2px solid #FFB000; }
.esc-cbl { font-family: 'D328DINC', 'D328DINB', Arial, sans-serif; font-size: 13px; color: #E8EAED; text-align: center; padding: 6px 3px 0; line-height: 14px; height: 30px; overflow: hidden; }
.esc-cbf { position: absolute; left: 6px; right: 5px; bottom: 5px; display: flex; justify-content: space-between; align-items: center; }
.esc-cba { font-family: 'D328DINR', 'D328R', Arial, sans-serif; font-size: 12px; color: #9AA0A6; }
.esc-cbd { width: 7px; height: 7px; border-radius: 4px; background: #34C759; }
.esc-cbd.out { width: auto; height: auto; border-radius: 3px; background: #FFB000; color: #111111; font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 11px; line-height: 13px; padding: 0 3px; }
.esc-cbft { display: flex; justify-content: space-between; align-items: center; margin-top: 10px; border-top: 1px solid #3A404A; padding-top: 12px; }
.esc-cbp { font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 15px; color: #9AA0A6; flex: 1; margin-right: 10px; }
.esc-cbp.a { color: #FFB000; }
.esc-cball { background: #2E333B; border-radius: 16px; padding: 8px 16px; font-family: 'D328DINB', 'D328B', Arial, sans-serif; font-size: 15px; color: #FFFFFF; }
#InstrumentContent { width: 100%; height: 100%; }
.ipad { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; overflow: hidden; font-family: $fR; font-size: 17px; }
.ico { display: inline-block; width: 22px; height: 22px; }
.ico svg { width: 100%; height: 100%; display: block; }
/* ---- wallpaper, home */
.wall { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; background-image: url('/Pages/VCockpit/Instruments/DO328/EFB/wall.jpg'); background-size: 744px 1133px; }
.wall-dim { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; }
.home { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; }
.widgets { position: absolute; left: 40px; top: 58px; width: 664px; display: flex; flex-wrap: wrap; justify-content: space-between; }
.wdg { border-radius: 24px; padding: 16px 18px; box-sizing: border-box; margin-bottom: 22px; box-shadow: 0 6px 20px rgba(0,0,0,0.18); }
.wdg.medium { width: 664px; height: 156px; }
.wdg.small { width: 321px; height: 156px; }
.wdg-head { display: flex; align-items: center; }
.wdg-ico { width: 22px; height: 22px; border-radius: 6px; margin-right: 8px; color: #fff; padding: 3px; box-sizing: border-box; }
.wdg-ico svg { width: 16px; height: 16px; display: block; }
.wdg-app { font-family: $fSB; font-size: 12px; letter-spacing: 0.6px; }
.wdg-route { font-family: $fB; font-size: 30px; margin-top: 8px; letter-spacing: 0.5px; }
.wdg-sub { font-size: 14px; margin-top: 2px; }
.wdg-row { display: flex; margin-top: 12px; }
.wdg-cell { flex: 1; }
.wdg-cl { font-size: 11px; font-family: $fM; letter-spacing: 0.3px; }
.wdg-cv { font-family: $fSB; font-size: 18px; margin-top: 2px; }
.clk-big { font-family: $fB; font-size: 46px; margin-top: 6px; letter-spacing: 1px; }
.clk-sub { font-size: 14px; margin-top: 2px; }
.ld-big { font-family: $fB; font-size: 38px; margin-top: 10px; }
.ld-st { font-family: $fSB; font-size: 14px; margin-top: 6px; }
.grid { position: absolute; left: 40px; top: 436px; width: 664px; display: flex; flex-wrap: wrap; }
.icon { width: 166px; text-align: center; margin-bottom: 26px; }
.icon-sq { width: 76px; height: 76px; border-radius: 18px; margin: 0 auto; box-shadow: 0 4px 12px rgba(0,0,0,0.25); position: relative; }
.icon-g { position: absolute; left: 16px; top: 16px; width: 44px; height: 44px; color: #fff; }
.icon.press .icon-sq { opacity: 0.6; }
.icon-l { font-family: $fM; font-size: 13px; color: #fff; margin-top: 7px; text-shadow: 0 1px 3px rgba(0,0,0,0.45); }
.dock { position: absolute; bottom: 24px; left: 113px; width: 518px; height: 104px; border-radius: 32px; display: flex; justify-content: space-around; align-items: center; }
.dock .icon { width: 100px; margin: 0; }
/* tiles */
.t-sys { background: linear-gradient(160deg, #193a5e, #0b1a2c); }
.t-sb { background: linear-gradient(160deg, #3d9bff, #0a5fd8); }
.t-wb { background: linear-gradient(160deg, #ffb340, #ff7a00); }
.t-qrh { background: linear-gradient(160deg, #ff6a55, #d92a22); }
.t-perf { background: linear-gradient(160deg, #3fd47a, #11934a); }
.t-charts { background: linear-gradient(160deg, #3fd4bd, #0a8f80); }
.t-set { background: linear-gradient(160deg, #a7a7ad, #6c6c72); }
.t-gray { background: #8E8E93; } .t-blue { background: #0A84FF; } .t-indigo { background: #5856D6; } .t-green { background: #34C759; }
.t-teal { background: #30B0C7; } .t-orange { background: #FF9500; } .t-brown { background: #A2845E; }
/* ---- status bar, home indicator */
.sbar { position: absolute; left: 0; top: 0; width: 744px; height: 24px; z-index: 40; display: flex; justify-content: space-between; align-items: center; padding: 0 22px; box-sizing: border-box; color: #fff; font-family: $fSB; font-size: 14px; }
.ipad.app-dark .sbar { color: #fff; }
.sb-l, .sb-r { display: flex; align-items: center; }
.sb-date { margin-left: 8px; font-family: $fM; }
.sb-wifi { width: 17px; height: 17px; margin-right: 7px; }
.sb-pct { margin-right: 5px; font-size: 13px; }
.sb-bat { width: 25px; height: 12px; border-radius: 4px; border: 1.5px solid currentColor; box-sizing: border-box; padding: 1.5px; opacity: 0.95; }
.sb-bat-fill { display: block; height: 100%; border-radius: 1.5px; background: currentColor; }
.sb-bat-fill.low { background: #FF3B30; }
.sb-bat-cap { width: 2px; height: 5px; border-radius: 0 1px 1px 0; background: currentColor; margin-left: 1px; opacity: 0.6; }
.hind { position: absolute; left: 0; bottom: 0; width: 744px; height: 26px; z-index: 45; }
.hind-bar { width: 140px; height: 5px; border-radius: 3px; margin: 13px auto 0; background: #fff; opacity: 0.85; }
.ipad.app-dark .hind-bar { background: #fff; }
/* ---- apps */
.apps { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; pointer-events: none; }
.appv { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; opacity: 0; visibility: hidden; transform: scale(0.9); transition: opacity 0.22s, transform 0.22s, visibility 0s 0.22s; overflow: hidden; }
.appv.on { opacity: 1; visibility: visible; transform: scale(1); transition: opacity 0.22s, transform 0.22s, visibility 0s 0s; pointer-events: auto; }
.pg { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; display: flex; flex-direction: column; }
.navbar { height: 50px; margin-top: 24px; display: flex; align-items: center; padding: 0 16px; flex-shrink: 0; }
.nav-l, .nav-r { width: 200px; display: flex; align-items: center; }
.nav-r { justify-content: flex-end; }
.nav-title { flex: 1; text-align: center; font-family: $fSB; font-size: 17px; }
.nav-btn { display: flex; align-items: center; font-size: 17px; padding: 6px 4px; }
.nav-btn .ico { width: 21px; height: 21px; margin-right: 5px; }
.nav-btn.bold { font-family: $fSB; }
.nav-btn.press, .nav-btn.busy { opacity: 0.4; }
.pg-body { flex: 1; position: relative; }
.scroll { overflow: hidden; position: relative; }
.scroll-in { position: relative; padding-bottom: 40px; }
.ltitle { font-family: $fB; font-size: 34px; padding: 0 20px 12px; letter-spacing: 0.2px; }
.sect { margin: 0 20px 24px; }
.list-h { font-size: 13px; padding: 0 16px 7px; text-transform: uppercase; letter-spacing: 0.3px; margin: 0 20px; }
.sect .list-h { margin: 0; }
.list { border-radius: 11px; overflow: hidden; }
.list-foot { font-size: 13px; padding: 7px 16px 0; line-height: 18px; }
.row { min-height: 46px; padding: 0 16px; display: flex; align-items: center; box-sizing: border-box; }
.row-ico { width: 30px; height: 30px; border-radius: 7px; margin-right: 14px; color: #fff; padding: 5px; box-sizing: border-box; flex-shrink: 0; }
.row-ico svg { width: 20px; height: 20px; display: block; }
.row-lc { flex: 1; padding: 11px 0; }
.row-l { font-size: 17px; }
.row-l.big { font-family: $fSB; font-size: 20px; }
.row-sub { font-size: 13px; margin-top: 2px; line-height: 17px; }
.row-sub.show { display: block; }
.row-v { font-size: 17px; margin-left: 12px; text-align: right; }
.row.bold .row-l, .row.bold .row-v { font-family: $fSB; }
.row.sel .row-l, .row.sel .row-v, .row.sel .chev { color: #fff; }
.chev { width: 14px; height: 14px; margin-left: 8px; }
.stepper { display: flex; align-items: center; border-radius: 9px; height: 32px; margin-left: 14px; }
.st-b { width: 46px; height: 32px; display: flex; align-items: center; justify-content: center; }
.st-b .ico { width: 18px; height: 18px; }
.st-b.press { opacity: 0.4; }
.st-sep { width: 1px; height: 18px; }
.switch { width: 51px; height: 31px; border-radius: 16px; position: relative; margin-left: 12px; transition: background 0.2s; flex-shrink: 0; }
.switch .knob { position: absolute; left: 2px; top: 2px; width: 27px; height: 27px; border-radius: 14px; background: #fff; box-shadow: 0 2px 4px rgba(0,0,0,0.25); transition: left 0.2s; }
.switch.on .knob { left: 22px; }
.seg { display: flex; border-radius: 9px; padding: 2px; }
.seg-i { flex: 1; text-align: center; font-family: $fSB; font-size: 14px; padding: 6px 12px; border-radius: 7px; }
.seg-wrap { margin: 0 20px 18px; }
.btn { height: 50px; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-family: $fSB; font-size: 17px; padding: 0 18px; }
.btn .ico { width: 20px; height: 20px; margin-right: 8px; }
.btn.small { height: 34px; border-radius: 17px; font-size: 15px; padding: 0 16px; margin-right: 10px; }
.btn.press { opacity: 0.5; }
.actions { display: flex; margin: 4px 20px 24px; }
.actions .btn { flex: 1; }
.actions .btn + .btn { margin-left: 12px; }
.row.quick { padding: 10px 16px; }
.empty { text-align: center; padding: 70px 50px; }
.empty.small { padding: 50px 30px; }
.empty-ico { width: 96px; height: 96px; border-radius: 22px; margin: 0 auto 22px; color: #fff; padding: 22px; box-sizing: border-box; }
.empty-ico svg { width: 52px; height: 52px; display: block; }
.empty-t { font-family: $fB; font-size: 24px; margin-bottom: 8px; }
.empty-m { font-size: 16px; line-height: 22px; margin-bottom: 24px; }
.empty .btn { display: inline-flex; }
/* SimBrief */
.hero { margin: 0 20px 10px; border-radius: 18px; padding: 18px 22px 16px; background: linear-gradient(160deg, #2f8cff, #0a4fb5); color: #fff; }
.hero-route { display: flex; align-items: center; }
.hero-apt { width: 230px; }
.hero-apt.r { text-align: right; }
.hero-code { font-family: $fB; font-size: 40px; letter-spacing: 1px; }
.hero-name { font-size: 13px; opacity: 0.85; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hero-mid { flex: 1; text-align: center; position: relative; height: 40px; }
.hero-line { position: absolute; left: 8px; right: 8px; top: 20px; border-top: 2px dashed rgba(255,255,255,0.6); }
.hero-ete { position: relative; top: -2px; display: inline-block; padding: 2px 10px; border-radius: 11px; background: rgba(255,255,255,0.22); font-family: $fSB; font-size: 14px; margin-top: 8px; }
.hero-sub { font-family: $fSB; font-size: 16px; margin-top: 10px; }
.hero-meta { font-size: 12px; opacity: 0.8; margin-top: 3px; }
.acct { font-size: 14px; margin: 0 20px 14px 36px; }
.stats { display: flex; flex-wrap: wrap; justify-content: space-between; margin: 0 20px 14px; }
.stat { width: 224px; border-radius: 12px; padding: 12px 14px; box-sizing: border-box; margin-bottom: 10px; }
.stat-l { font-size: 12px; text-transform: uppercase; letter-spacing: 0.3px; }
.stat-v { font-family: $fSB; font-size: 22px; margin-top: 4px; }
.mono { font-family: 'Courier New', Courier, monospace; font-size: 13px; line-height: 17px; white-space: pre-wrap; border-radius: 11px; margin: 0 20px 18px; padding: 14px 16px; }
.mono.ofp { font-size: 11.5px; line-height: 14.5px; }
/* W&B */
.cabin { position: relative; height: 170px; }
.cab-hull { position: absolute; left: 6px; top: 6px; width: 660px; height: 156px; border: 2px solid; border-radius: 78px 26px 26px 78px; box-sizing: border-box; }
.cab-aisle { position: absolute; left: 92px; top: 76px; width: 490px; height: 34px; border-radius: 8px; opacity: 0.6; }
.cab-nose { display: none; }
.cab-hold { position: absolute; top: 16px; width: 104px; height: 136px; border: 2px dashed; border-radius: 12px; box-sizing: border-box; text-align: center; font-size: 12px; padding-top: 44px; }
.cab-hold-t { font-family: $fSB; font-size: 13px; }
.cab-hold-v { font-size: 12px; margin-top: 3px; }
.seat { position: absolute; width: 26px; height: 26px; border-radius: 7px; border: 2px solid; box-sizing: border-box; font-family: $fSB; font-size: 10px; text-align: center; line-height: 22px; }
.seat.crew { border: none; line-height: 26px; font-size: 9px; }
.seat.press { opacity: 0.5; }
.loadsheet { display: flex; padding: 14px 14px 10px; margin: 0 20px 14px; }
.ls-tbl { flex: 1; margin-right: 10px; }
.ls-r { display: flex; height: 44px; align-items: center; }
.ls-r.head { height: 28px; }
.ls-r.head .ls-c { font-size: 11px; text-transform: uppercase; letter-spacing: 0.3px; }
.ls-c { flex: 1; text-align: right; font-size: 15px; font-family: $fM; }
.ls-c.k { flex: 1.5; text-align: left; font-family: $fR; }
.ls-c.red { font-family: $fB; }
.env { width: 290px; height: 236px; }
.env svg { width: 290px; height: 236px; display: block; }
.chips2 { display: flex; flex-wrap: wrap; margin: 0 20px 18px; }
.chk { padding: 7px 12px; border-radius: 15px; font-size: 13px; margin: 0 8px 8px 0; display: flex; align-items: center; }
.chk .dot { width: 8px; height: 8px; border-radius: 4px; margin-right: 7px; }
/* Settings split view */
.split { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; display: flex; }
.side { width: 300px; height: 1133px; position: relative; box-sizing: border-box; padding-top: 30px; flex-shrink: 0; }
.side .row-v { display: none; }
.side .row-l { white-space: nowrap; }
.side .scroll-in { padding-top: 10px; }
.side .sect { margin: 0 14px 20px; }
.side-t { padding-top: 8px; }
.detail { flex: 1; display: flex; flex-direction: column; height: 1133px; min-width: 0; overflow: hidden; }
.detail .nav-l, .detail .nav-r { width: 50px; }
.prof { margin: 0 14px 20px; }
.prof .row { padding: 12px 14px; }
.avatar { width: 58px; height: 58px; border-radius: 29px; background: linear-gradient(160deg, #a5b4c8, #6c7a8e); color: #fff; padding: 15px; box-sizing: border-box; margin-right: 14px; }
.avatar svg { width: 28px; height: 28px; display: block; }
.appear { display: flex; justify-content: space-around; padding: 22px 10px 16px; margin: 0 20px 12px; }
.ap-opt { text-align: center; width: 140px; }
.ap-prev { width: 112px; height: 170px; border-radius: 14px; border: 1px solid; margin: 0 auto 10px; padding: 12px 10px; box-sizing: border-box; }
.ap-prev.light { background: #F2F2F7; } .ap-prev.dark { background: #1C1C1E; }
.ap-bar { height: 10px; border-radius: 5px; width: 60%; margin-bottom: 12px; }
.ap-prev.light .ap-bar { background: #C7C7CC; } .ap-prev.dark .ap-bar { background: #48484A; }
.ap-card { height: 44px; border-radius: 8px; margin-bottom: 10px; }
.ap-card.short { height: 30px; }
.ap-prev.light .ap-card { background: #FFFFFF; } .ap-prev.dark .ap-card { background: #2C2C2E; }
.ap-t { font-size: 15px; margin-bottom: 10px; }
.radio { width: 22px; height: 22px; border-radius: 11px; border: 2px solid; box-sizing: border-box; margin: 0 auto; }
.slider-row { padding: 14px 16px; }
.hslider { flex: 1; height: 6px; border-radius: 3px; position: relative; margin: 0 16px; }
.hs-fill { position: absolute; left: 0; top: 0; height: 6px; border-radius: 3px; }
.hs-knob { position: absolute; top: -11px; width: 28px; height: 28px; border-radius: 14px; background: #fff; box-shadow: 0 2px 6px rgba(0,0,0,0.3); }
.small-sun { width: 16px; height: 16px; } .big-sun { width: 24px; height: 24px; }
/* QRH (v0.46) */
.qside { display: flex; flex-direction: column; }
.qs-head { flex-shrink: 0; }
.qs-list { flex: 1; position: relative; }
.qs-search { display: flex; align-items: center; margin: 0 14px 12px; }
.sfield { flex: 1; height: 36px; border-radius: 10px; display: flex; align-items: center; padding: 0 10px; }
.s-ico { width: 17px; height: 17px; margin-right: 7px; }
.s-txt { font-size: 16px; white-space: nowrap; overflow: hidden; }
.s-caret { display: none; }
.split.searching .s-caret { display: block; }
.s-cancel { display: none; margin-left: 10px; }
.split.searching .s-cancel { display: flex; }
.qs-seg { margin: 0 14px 14px; }
.qs-seg .seg-i { padding: 6px 4px; font-size: 13px; }
.qside .row-l { white-space: normal; font-size: 15px; line-height: 19px; }
.qrow { padding-left: 12px; }
.qrow .row-lc { padding: 9px 0; }
.qdot { width: 8px; height: 8px; border-radius: 4px; margin-right: 10px; flex-shrink: 0; }
.qst { margin-left: 8px; flex-shrink: 0; display: flex; align-items: center; }
.qst-ok { width: 18px; height: 18px; }
.qst-n { font-family: $fM; font-size: 13px; }
.qs-hint { padding: 24px 20px; text-align: center; font-size: 15px; }
.split.noside .side { display: none; }
.qdetail .nav-l, .qdetail .nav-r { width: 112px; }
.qdetail .nav-title { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.qback-t { max-width: 72px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.qh { padding: 2px 20px 14px; }
.qh-k { font-family: $fSB; font-size: 12px; letter-spacing: 0.5px; }
.qh-t { font-family: $fB; font-size: 26px; line-height: 31px; margin-top: 4px; }
.qh-s { font-family: $fM; font-size: 15px; margin-top: 3px; }
.qh-cas { display: flex; flex-wrap: wrap; margin-top: 10px; }
.cas-chip { padding: 3px 9px; border-radius: 6px; font-family: $fB; font-size: 13px; margin: 0 6px 6px 0; letter-spacing: 0.3px; border: 1.5px solid; }
.qh-all { font-size: 12px; margin-top: -2px; }
.qh-mode { font-family: $fM; font-size: 13px; margin-top: 8px; }
.qprog { display: flex; align-items: center; margin-top: 12px; }
.qprog-bar { flex: 1; height: 6px; border-radius: 3px; overflow: hidden; }
.qprog-fill { height: 6px; border-radius: 3px; width: 0; transition: width 0.25s; }
.qprog-t { font-family: $fSB; font-size: 13px; margin-left: 12px; width: 80px; text-align: right; }
.qbody { margin: 0 16px 16px; border-radius: 12px; overflow: hidden; padding: 4px 0; }
.qs-step { display: flex; align-items: flex-start; padding: 10px 12px 10px 6px; position: relative; }
.q-n { width: 30px; flex-shrink: 0; font-family: $fSB; font-size: 15px; text-align: right; margin-right: 10px; padding-top: 3px; }
.q-tx { flex: 1; display: flex; flex-wrap: wrap; align-items: flex-start; font-size: 16px; line-height: 22px; min-width: 0; }
.q-c { flex: 0 1 auto; }
.q-lead { flex: 1 1 16px; min-width: 16px; height: 0; border-bottom: 2px dotted; margin: 15px 6px 0; }
.q-r { flex: 0 1 auto; max-width: 62%; text-align: right; font-family: $fSB; margin-left: auto; }
.qs-step.nor .q-c { flex: 1; }
.q-who { width: 42px; flex-shrink: 0; font-family: $fSB; font-size: 12px; text-align: center; padding-top: 4px; }
.q-box { width: 26px; height: 26px; border-radius: 13px; border: 2px solid; margin-left: 10px; flex-shrink: 0; box-sizing: border-box; padding: 3px; color: transparent; }
.q-box .ico { width: 16px; height: 16px; display: block; }
.qs-step.press .q-box { opacity: 0.5; }
.qs-step.off, .qs-i.off, .qs-note.off, .qs-tbl.off, .qs-end.off { opacity: 0.32; }
.qs-cond { display: flex; align-items: center; margin: 8px 12px 4px; padding: 10px 12px; border-radius: 10px; font-family: $fSB; font-size: 16px; line-height: 21px; }
.qs-cond.lv2 { font-size: 15px; } .qs-cond.lv3 { font-size: 14.5px; }
.q-radio { width: 20px; height: 20px; border-radius: 10px; border: 2px solid; margin-right: 11px; flex-shrink: 0; box-sizing: border-box; }
.q-ct { flex: 1; }
.qs-cond.off .q-radio, .qs-cond.off .q-ct { opacity: 0.35; }
.qs-cond.press { opacity: 0.7; }
.q-na { display: none; margin-left: 10px; padding: 4px 11px; border-radius: 13px; font-family: $fSB; font-size: 13px; flex-shrink: 0; }
.q-na.shown { display: block; }
.q-na.press { opacity: 0.5; }
.qs-i { padding: 7px 16px 3px 46px; font-family: $fM; font-size: 15px; line-height: 20px; }
.qs-note { margin: 6px 14px; padding: 9px 12px; border-radius: 9px; border-left: 4px solid; }
.qn-k { font-family: $fB; font-size: 11px; letter-spacing: 0.7px; margin-bottom: 3px; }
.qn-t { font-size: 14.5px; line-height: 19px; }
.qs-end { display: flex; align-items: center; margin: 6px 40px 12px; }
.qe-l { flex: 1; height: 1px; }
.qe-t { font-family: $fB; font-size: 11px; letter-spacing: 1.6px; margin: 0 10px; }
.qs-link { display: flex; align-items: center; margin: 0 16px 8px 46px; padding: 7px 12px; border-radius: 10px; font-family: $fSB; font-size: 14px; line-height: 18px; }
.qs-link .ico { width: 16px; height: 16px; margin-right: 7px; flex-shrink: 0; }
.qs-link.press { opacity: 0.5; }
.qs-tbl { margin: 6px 14px 10px; }
.qt-t { font-family: $fSB; font-size: 12px; text-transform: uppercase; letter-spacing: 0.3px; margin-bottom: 5px; }
.qt { border-radius: 8px; overflow: hidden; border: 1px solid; }
.qt-r { display: flex; }
.qt-c { flex: 1; padding: 6px 8px; font-size: 13px; line-height: 17px; min-width: 0; word-wrap: break-word; }
.qt-c:first-child { flex: 1.7; }
.qt-r.h .qt-c { font-family: $fSB; font-size: 11.5px; }
.qt-r.sec .qt-c:first-child { font-family: $fSB; }
.qs-tbl.wide .qt-c { font-size: 11px; line-height: 14px; padding: 4px 4px; }
.qs-tbl.wide .qt-r.h .qt-c { font-size: 10px; }
.qfoot { margin: 0 16px 30px; }
.qdone { display: flex; align-items: center; padding: 14px 16px; border-radius: 12px; }
.qdone-i { width: 30px; height: 30px; border-radius: 15px; color: #fff; padding: 6px; box-sizing: border-box; flex-shrink: 0; }
.qdone-i svg { width: 18px; height: 18px; display: block; }
.qdone-t { font-family: $fSB; font-size: 16px; margin-left: 12px; }
.qnext { margin-top: 12px; }
.qnext .ico { margin: 0 0 0 8px; }
.qnext.tinted .ico { margin: 0 8px 0 0; }
.bn-ico.alert { background: #FF3B30; }
/* Failures (v0.47) */
.t-fail { background: linear-gradient(160deg, #ffb340, #e8501f); }
.t-red { background: #FF3B30; }
/* Ground (GSX) */
.t-gnd { background: linear-gradient(160deg, #8f8cff, #4c48d6); }
.gsx .side .row-v { display: block; }
.gs-where { margin: -4px 20px 14px; font-size: 15px; }
.gs-msg { margin: 0 20px 16px; border-radius: 12px; padding: 12px 14px; display: flex; align-items: flex-start; }
.gs-msg .ico { width: 20px; height: 20px; margin-right: 10px; flex-shrink: 0; }
.gs-msg-t { font-size: 15px; line-height: 20px; }
.gs-grid { display: flex; flex-wrap: wrap; margin: 0 14px 6px 20px; }
.gs-tile { width: 196px; height: 132px; box-sizing: border-box; border-radius: 14px; padding: 12px 12px 0; margin: 0 6px 12px 0; position: relative; overflow: hidden; }
.gs-tile.press { opacity: 0.6; }
.gs-tile.off { opacity: 0.62; }
.gs-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.gs-ic { width: 36px; height: 36px; border-radius: 10px; padding: 7px; box-sizing: border-box; flex-shrink: 0; }
.gs-ic svg { width: 22px; height: 22px; display: block; }
.gs-chip { font-family: $fSB; font-size: 12px; padding: 3px 8px; border-radius: 10px; white-space: nowrap; margin-left: 8px; }
.gs-name { font-family: $fSB; font-size: 17px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.gs-sub { font-size: 13px; margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.gs-bar { height: 5px; border-radius: 3px; overflow: hidden; }
.gs-bar-f { height: 5px; border-radius: 3px; width: 0; transition: width 0.4s; }
.gs-tile .gs-bar { position: absolute; left: 12px; right: 12px; bottom: 12px; }
.gs-bar.wide { margin: 9px 0 2px; }
.gs-foot { margin: 0 20px 20px; }
.gs-boot { margin: 0 20px; border-radius: 14px; padding: 20px; }
.gs-boot-t { font-family: $fB; font-size: 20px; margin-bottom: 16px; }
.gs-bar-row { margin-bottom: 12px; } .gs-bar-l { font-size: 14px; margin-bottom: 6px; }
.gs-bar-row .gs-bar { height: 7px; } .gs-bar-row .gs-bar-f { height: 7px; }
.gs-mh { margin: 0 20px 14px; border-radius: 12px; padding: 14px 16px; }
.gs-mh-t { font-family: $fSB; font-size: 18px; line-height: 23px; } .gs-mh-s { font-size: 14px; margin-top: 3px; }
.gs-search { margin: 0 20px 14px; display: flex; }
.gs-menu { margin: 0 20px 8px; }
.gs-opt { min-height: 52px; }
.gs-key { width: 24px; height: 24px; border-radius: 12px; font-family: $fSB; font-size: 13px; line-height: 24px; text-align: center; margin-right: 12px; flex-shrink: 0; }
.gs-oi { width: 30px; height: 30px; margin-right: 12px; flex-shrink: 0; }
.gs-oi.wide { width: 80px; height: 20px; }
/* v1.84 aircraft map */
.acp-card { margin: 0 20px 14px; border-radius: 14px; padding: 0 0 12px; overflow: hidden; }
.acp { position: relative; }
.acp-art { position: absolute; left: 0; top: 0; }
.acp-art svg { display: block; }
.acp-pin { position: absolute; width: 0; height: 0; }
.acp-dot { position: absolute; left: -16px; top: -16px; width: 32px; height: 32px; border-radius: 16px; box-sizing: border-box; padding: 6px; }
.acp-dot .ico { display: block; width: 20px; height: 20px; } .acp-dot svg { width: 20px; height: 20px; display: block; }
.acp-dot.press, .acp-tx.press { opacity: 0.55; }
.acp-badge { position: absolute; right: -8px; top: -7px; min-width: 18px; height: 18px; border-radius: 9px; font-family: $fSB; font-size: 11px; line-height: 18px; text-align: center; padding: 0 5px; box-sizing: border-box; display: none; }
.acp-tx { position: absolute; left: -62px; top: 18px; width: 124px; text-align: center; }
.acp-pin.lab-r .acp-tx { left: 21px; top: -13px; text-align: left; }
.acp-pin.lab-l .acp-tx { left: -145px; top: -13px; text-align: right; }
.acp-pin.lab-t .acp-tx { top: -52px; }
.acp-pill { display: inline-block; border-radius: 6px; padding: 1px 5px 1px; }
.acp-lab { font-family: $fSB; font-size: 11.5px; line-height: 14px; white-space: nowrap; }
.acp-sub { font-family: $fM; font-size: 10.5px; line-height: 13px; white-space: nowrap; display: none; }
.acp-legend { display: flex; justify-content: center; flex-wrap: wrap; font-size: 12px; line-height: 16px; padding: 2px 8px 0; }
.acp-li { display: flex; align-items: center; margin: 0 6px; }
.acp-ld { width: 10px; height: 10px; border-radius: 5px; margin-right: 5px; display: inline-block; }
.gs-loc { margin: 0 20px 8px; border-radius: 14px; padding: 12px 14px; display: flex; align-items: center; }
.gs-loc-ic { width: 40px; height: 40px; border-radius: 20px; padding: 9px; box-sizing: border-box; margin-right: 12px; flex-shrink: 0; }
.gs-loc-ic .ico, .gs-loc-ic svg { width: 22px; height: 22px; display: block; }
.gs-loc-t { font-family: $fB; font-size: 20px; line-height: 24px; } .gs-loc-s { font-size: 14px; line-height: 18px; margin-top: 1px; }
.gs-svc .gs-chip { margin-left: 8px; flex-shrink: 0; }
.gs-svc .gs-bar.wide { margin: 6px 0 4px; }
.gs-off { margin: 0 20px 14px; border-radius: 14px; padding: 12px 14px; display: flex; align-items: center; }
.gs-off .row-ico { margin-right: 12px; } .gs-off-tc { flex: 1; min-width: 0; }
.gs-off-t { font-family: $fSB; font-size: 15px; line-height: 19px; } .gs-off-m { font-size: 13px; line-height: 17px; margin-top: 2px; }
.gs-off .btn.small { margin: 0 0 0 10px; flex-shrink: 0; }
.fo-stats { display: flex; margin: 0 20px 22px; }
.fo-stat { flex: 1; border-radius: 12px; padding: 9px 14px 10px; margin-right: 10px; }
.fo-stat:last-child { margin-right: 0; }
.fo-stat.press { opacity: 0.6; }
.fo-n { font-family: $fB; font-size: 26px; line-height: 31px; } .fo-l { font-size: 13px; line-height: 16px; }
.fo-foot { margin: -8px 20px 20px; }
.fail .detail .nav-l, .fail .detail .nav-r { width: 112px; }
.fail .side .row-v { display: block; }
.row-v.badge { min-width: 22px; height: 22px; border-radius: 11px; font-family: $fSB; font-size: 13px; line-height: 22px; text-align: center; padding: 0 7px; box-sizing: border-box; }
.row-v.small { font-size: 13px; }
.fdot { width: 10px; height: 10px; border-radius: 5px; margin-right: 12px; flex-shrink: 0; }
.fst { font-family: $fSB; font-size: 12px; letter-spacing: 0.3px; margin-right: 6px; }
.fcas { display: flex; flex-wrap: wrap; margin-top: 6px; }
.fcas .cas-chip { font-size: 11px; padding: 2px 6px; margin: 0 5px 4px 0; border-width: 1.2px; }
.frow .btn.small { margin: 0 0 0 10px; flex-shrink: 0; }
.fchips { display: flex; flex-wrap: wrap; padding: 12px 12px 4px; }
.fchip { padding: 7px 12px; border-radius: 16px; font-family: $fM; font-size: 14px; margin: 0 8px 8px 0; }
.fchip.press { opacity: 0.6; }
.fs-detail { margin: 0 20px 10px; padding: 0; }
.fs-qrh { margin-top: 14px; }
.sheet .seg-wrap { margin: 4px 20px 12px; }
.sheet .row-v .seg { min-width: 220px; }
.bn-app { font-family: $fSB; font-size: 11px; text-transform: uppercase; letter-spacing: 0.4px; margin-bottom: 1px; }
/* ---- banner, sheets, alerts, keyboard, control center */
.banner { position: absolute; left: 152px; top: 30px; width: 440px; border-radius: 20px; padding: 12px 16px; box-sizing: border-box; display: flex; align-items: center; z-index: 80; transform: translateY(-150px); transition: transform 0.3s; }
.banner.on { transform: translateY(0); }
.bn-ico { width: 34px; height: 34px; border-radius: 9px; margin-right: 12px; color: #fff; padding: 6px; box-sizing: border-box; flex-shrink: 0; }
.bn-ico svg { width: 22px; height: 22px; display: block; }
.bn-ico.ok { background: #34C759; } .bn-ico.warn { background: #FF9500; } .bn-ico.info { background: #0A84FF; }
.bn-h { font-family: $fSB; font-size: 15px; } .bn-m { font-size: 13px; margin-top: 2px; line-height: 17px; }
.modal-layer { position: absolute; left: 0; top: 0; width: 744px; height: 0; overflow: visible; z-index: 60; }
.modal-dim { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; background: rgba(0,0,0,0.35); }
.sheet { position: absolute; left: 112px; top: 120px; width: 520px; border-radius: 14px; padding-bottom: 20px; overflow: hidden; }
.sheet-nav { display: flex; align-items: center; height: 56px; padding: 0 16px; }
.sheet-nav .nav-btn { width: 90px; } .sheet-nav .nav-btn.bold { justify-content: flex-end; }
.sheet-title { flex: 1; text-align: center; font-family: $fSB; font-size: 17px; }
.sheet-list { margin: 10px 20px 0; }
.tf { flex: 2; margin-left: 12px; padding: 8px 10px; border-radius: 8px; font-size: 17px; display: flex; align-items: center; min-height: 22px; }
.caret { width: 2px; height: 22px; margin-left: 1px; animation: blink 1s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0; } }
.sheet .list-foot { margin: 0 20px; }
.alert { position: absolute; left: 222px; top: 420px; width: 300px; border-radius: 14px; text-align: center; overflow: hidden; }
.al-t { font-family: $fSB; font-size: 17px; padding: 20px 16px 4px; }
.al-m { font-size: 13px; line-height: 18px; padding: 0 16px 18px; }
.al-btns { display: flex; }
.al-btns.col { flex-direction: column; }
.al-btn { flex: 1; height: 44px; line-height: 44px; font-size: 17px; }
.al-btn.bold { font-family: $fSB; }
.kb { position: absolute; left: 0; bottom: 0; width: 744px; height: 300px; z-index: 70; padding-top: 8px; box-sizing: border-box; transform: translateY(320px); transition: transform 0.25s; }
.kb.on { transform: translateY(0); }
.kb-row { display: flex; padding: 0 6px; margin-bottom: 9px; }
.kb-row.r1 { padding-left: 34px; }
.kb-k { flex: 1; height: 60px; margin: 0 4px; border-radius: 7px; display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 1px 0 rgba(0,0,0,0.3); }
.kb-k .ico { width: 26px; height: 26px; }
.kb-k.sp { font-size: 16px; }
.kb-k.bs, .kb-k.sh { flex: 1.35; } .kb-k.ret { flex: 1.9; } .kb-k.sp.sp { flex: 1; } .kb-k.num, .kb-k.abc { flex: 1.3; } .kb-k.hide { flex: 1.1; }
.kb-row.r3 .kb-k:nth-child(2) { flex: 6; }
.kb-k.press { opacity: 0.5; }
.cc { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; z-index: 65; display: none; }
.cc.on { display: block; }
.cc-shade { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; background: rgba(0,0,0,0.40); }
.cc-panel { position: absolute; right: 26px; top: 46px; display: flex; }
.cc-tile { border-radius: 24px; background: rgba(44,44,48,0.94); color: #fff; }
.cc-brt { width: 112px; height: 240px; position: relative; overflow: hidden; margin-right: 14px; }
.cc-brt-fill { position: absolute; left: 0; bottom: 0; width: 112px; background: #fff; }
.cc-brt-ico { position: absolute; left: 41px; bottom: 18px; width: 30px; height: 30px; color: #8e8e93; }
.cc-col { width: 200px; }
.cc-btn { height: 70px; display: flex; align-items: center; padding: 0 14px; margin-bottom: 15px; }
.cc-round { width: 44px; height: 44px; border-radius: 22px; background: rgba(255,255,255,0.18); padding: 11px; box-sizing: border-box; margin-right: 12px; }
.cc-round svg { width: 22px; height: 22px; display: block; }
.cc-btn.on .cc-round { background: #0A84FF; }
.cc-lbl { font-family: $fSB; font-size: 15px; }
.dim { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; background: #000; opacity: 0; pointer-events: none; z-index: 100; }
/* ---- 328 Systems app (legacy pages, always dark) */
.sys { position: absolute; left: 0; top: 0; width: 744px; height: 1133px; background: #0a0e13; color: #dfe6ee; font-family: $fR; display: flex; flex-direction: column; }
.sys-head { height: 46px; margin-top: 24px; display: flex; align-items: center; justify-content: space-between; padding: 0 18px; flex-shrink: 0; }
.sys-title { font-family: $fB; font-size: 22px; color: #fff; }
.sys-body { flex: 1; position: relative; }

/* v0.51 Ground app > Refuel: the REFUEL / DEFUEL panel (hardware look, same in light and dark) */
.rp-wrap { position: relative; margin: 22px 16px 14px; }
.rp { position: relative; background: #36383B; border-radius: 10px; padding: 26px 8px 10px; color: #F2F2F2; font-family: $fM; box-shadow: inset 0 0 0 2px #2A2B2D, 0 2px 8px rgba(0,0,0,0.35); }
.rp-top { position: absolute; top: -14px; left: 50%; transform: translateX(-50%); display: flex; align-items: center; gap: 8px; }
.rp-body { display: flex; }
.rp-auto { flex: 1.15; padding-right: 8px; border-right: 2px solid #E8E8E8; position: relative; }
.rp-man { flex: 1; padding-left: 8px; }
.rp-row { display: flex; align-items: center; justify-content: space-around; margin: 4px 0; }
.rp-lbl { text-align: center; white-space: pre-line; line-height: 1.05; }
.rp-lbl.big { font-size: 15px; letter-spacing: 0.5px; } .rp-lbl.small { font-size: 10px; } .rp-lbl.tiny { font-size: 9px; }
.rp-lbl.c { margin: 2px 0; }
.rp-lamp { width: 34px; height: 13px; border-radius: 2px; background: #4D4F52; box-shadow: inset 0 0 0 1px #222; }
.rp-lamp.red.on { background: #E5132B; box-shadow: 0 0 8px rgba(229,19,43,0.8); }
.rp-lamp.grn.on { background: #A6DB1E; box-shadow: 0 0 8px rgba(166,219,30,0.7); }
.rp-lamp.hz { width: 40px; height: 12px; } .rp-lamp.vt { width: 12px; height: 26px; }
.rp-disp { background: #4A4C4F; border: 1px solid #222; border-radius: 2px; width: 74px; height: 30px; line-height: 30px; text-align: right; padding-right: 5px;
  font-family: $fSB; font-size: 22px; color: #A6DB1E; letter-spacing: 1px; box-sizing: border-box; }
.rp.dark .rp-disp { color: transparent; }
.rp-disp.wide { width: 86px; }
.rp-row.units { margin: 2px 0 0; } .rp-pill { width: 22px; height: 8px; border-radius: 4px; background: #4D4F52; } .rp-pill.on { background: #A6DB1E; }
.rp-row.pre { justify-content: space-between; }
.rp-inc { display: flex; flex-direction: column; align-items: center; }
.rp-cap { text-align: center; font-size: 17px; margin-top: 6px; letter-spacing: 1px; }
.rp-de { position: absolute; left: -7px; top: 30px; writing-mode: vertical-rl; font-size: 9px; letter-spacing: 3px; color: #DDD; }
.rp-row.sw { align-items: center; }
.rp-tg { position: relative; width: 34px; height: 46px; }
.rp-tg-nut { position: absolute; left: 3px; top: 9px; width: 28px; height: 28px; border-radius: 50%; background: radial-gradient(circle at 40% 35%, #8A8C90, #3C3E41); box-shadow: 0 0 0 2px #26272A; }
.rp-tg-lv { position: absolute; left: 11px; width: 12px; height: 24px; border-radius: 6px; background: linear-gradient(90deg, #BFC1C4, #F4F4F4 45%, #8E9094); box-shadow: 0 1px 2px rgba(0,0,0,0.6); transition: top 0.12s; }
.rp-tg-lv.p1 { top: -2px; } .rp-tg-lv.z { top: 11px; } .rp-tg-lv.m1 { top: 24px; }
.rp-tg.h { width: 50px; height: 34px; } .rp-tg.h .rp-tg-nut { left: 11px; top: 3px; }
.rp-tg.h .rp-tg-lv { top: 11px; width: 24px; height: 12px; transition: left 0.12s; } .rp-tg.h .rp-tg-lv.m1 { left: -2px; } .rp-tg.h .rp-tg-lv.z { left: 13px; } .rp-tg.h .rp-tg-lv.p1 { left: 28px; }
.rp-tg.guarded::after { content: ''; position: absolute; left: 2px; top: -3px; right: 2px; bottom: -3px; border: 2px solid #C8102E; border-radius: 6px; opacity: 0.85; pointer-events: none; }
.rp-tg.rp-t-master .rp-tg-lv { height: 30px; }
.rp-zones { position: absolute; left: -6px; right: -6px; top: -6px; bottom: -6px; display: flex; flex-direction: column; }
.rp-zones.h { flex-direction: row; }
.rp-zone { flex: 1; }
.rp-zone.press { background: rgba(255,255,255,0.10); border-radius: 6px; }
.rp-cover { position: absolute; left: 0; top: -14px; right: 0; bottom: 0; border-radius: 10px; background: repeating-linear-gradient(135deg, #3E4F7A, #3E4F7A 10px, #374769 10px, #374769 20px);
  display: flex; flex-direction: column; align-items: center; justify-content: center; color: #FFFFFF; box-shadow: inset 0 0 0 3px #26324F; }
.rp-cover-t { font-family: $fB; font-size: 22px; letter-spacing: 2px; } .rp-cover-s { font-size: 14px; margin-top: 6px; opacity: 0.85; }

/* v0.55 Performance app: speed tiles, field-length bar, flags */
.pf-card { margin: 0 20px 14px; border-radius: 16px; padding: 14px 16px 12px; }
.pf-tiles { display: flex; }
.pf-t { flex: 1; text-align: center; padding: 2px 0; }
.pf-tl { font-family: $fSB; font-size: 13px; letter-spacing: 0.6px; }
.pf-tv { font-family: $fB; font-size: 38px; margin-top: 2px; }
.pf-tu { font-size: 12px; margin-top: -2px; }
.pf-sub { display: flex; justify-content: space-between; margin-top: 12px; font-size: 14px; }
.pf-bar { height: 10px; border-radius: 5px; margin-top: 8px; position: relative; overflow: hidden; }
.pf-bar-f { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 5px; }
.pf-flags { margin-top: 8px; }
.pf-flag { display: inline-block; font-family: $fSB; font-size: 12px; padding: 3px 8px; border-radius: 8px; margin: 4px 6px 0 0; }
.pf-note { font-size: 12px; margin: 10px 2px 0; line-height: 1.35; }
/* v1.31 Cabin app (attendant panel 19VE) */
.t-cab { background: linear-gradient(160deg, #ff7aa8, #d6336c); }
.cab-sub { margin: -6px 20px 16px; font-size: 15px; }
.cab-row .seg-i { white-space: nowrap; }
.cab-row .btn.small { margin: 0 0 0 12px; flex-shrink: 0; }
.fa-panel { display: flex; align-items: flex-end; margin: 0 20px 20px; padding: 12px 14px 14px; border-radius: 14px; background: #2B2E34; box-shadow: inset 0 0 0 1px #3C4048; }
.fa-grp { margin-right: 14px; }
.fa-grp-t { font-family: $fSB; font-size: 10px; letter-spacing: 0.8px; color: #C8CCD4; text-align: center; margin-bottom: 6px; white-space: nowrap; }
.fa-lamps { display: flex; }
.fa-lamp { width: 54px; height: 46px; margin-right: 5px; border-radius: 5px; background: #141518; border: 1px solid #3A3D44; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; justify-content: center; font-family: $fB; font-size: 9.5px; line-height: 11px; letter-spacing: 0.3px; color: #555963; }
.fa-lamp:last-child { margin-right: 0; }
.fa-lamp.on { background: #F5F1E4; border-color: #FFFBEA; color: #15161A; box-shadow: 0 0 10px rgba(255,246,214,0.55); }
.fa-lamp.amb.on { background: #FFB02E; border-color: #FFC861; color: #2A1600; box-shadow: 0 0 10px rgba(255,176,46,0.6); }
.fa-grp-test { margin-right: 0; margin-left: auto; }
.fa-test { width: 64px; height: 46px; border-radius: 23px; background: #4A4E57; color: #E6E8EC; font-family: $fSB; font-size: 12px; line-height: 46px; text-align: center; box-shadow: 0 2px 0 #1C1E22; }
.fa-test.press { background: #63687A; box-shadow: none; transform: translateY(1px); }
.cab-psu { height: 170px; }
.cab-lav { position: absolute; top: 16px; width: 60px; height: 40px; border: 2px solid; border-radius: 9px; box-sizing: border-box; text-align: center; font-family: $fSB; font-size: 11px; line-height: 36px; }
.cab-legend { display: flex; align-items: center; font-size: 12px; padding: 2px 16px 12px; }
.cab-legend span { margin-right: 6px; }
.lg-rdg, .lg-call { display: inline-block; width: 14px; height: 14px; border-radius: 4px; box-sizing: border-box; margin-left: 10px; }
.lg-rdg { background: #FFD60A; border: 1.5px solid #D9B300; margin-left: 0; }
.lg-call { border: 2px solid #FF9500; }
.info-lamps { display: flex; padding: 12px 12px 6px; flex-wrap: wrap; }
.info-lamp { flex: 1; min-width: 140px; margin: 0 4px 8px; padding: 10px 8px; border-radius: 8px; text-align: center; font-family: $fB; font-size: 12px; letter-spacing: 0.5px; }
.info-lamp.on { background: #F5F1E4; color: #15161A; box-shadow: 0 0 8px rgba(255,246,214,0.5); }

"""

LEGACY = open(os.path.join(os.path.dirname(__file__), 'efb_legacy.css')).read()

def themed(css, tok):
    out = []
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        sels = [s.strip() for s in m.group(1).split(',') if s.strip()]
        body = re.sub(r'\$(\w+)', lambda k: tok[k.group(1)], m.group(2))
        yield sels, body

lines = ['/* DO328 EFB - generated by efb_css.py (iPad shell light / dark + legacy 328 SYSTEMS pages under .sys); do not edit by hand */']
static = re.sub(r'\$f(R|M|SB|B)', lambda m: F[m.group(1)], STATIC)
lines.append(static.strip())
for name, tok in (('light', LIGHT), ('dark', DARK)):
    for sels, body in themed(THEMED, tok):
        lines.append(', '.join('.ipad.%s %s' % (name, s) if not s.startswith('.ipad') else s.replace('.ipad', '.ipad.%s' % name, 1) for s in sels) + ' {' + body + '}')
# legacy pages: scope every selector under .sys
for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', LEGACY, flags=re.S)):
    sels = [s.strip() for s in m.group(1).split(',') if s.strip()]
    lines.append(', '.join('.sys ' + s for s in sels) + ' {' + m.group(2) + '}')
open(os.path.join(os.path.dirname(__file__), 'Efb.css'), 'w').write('\n'.join(lines) + '\n')
print('Efb.css', sum(len(l) for l in lines), 'chars')

/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/common" />
// DO328JET - GP-300 guidance panel + basic AFCS modes on the sim autopilot (PFD pass, 2026-10-07).  the author: "Would it be possible to get the
// basic modes of autopilot hooked up to it as well? HDG, V/S, and ALT?"
// Sources: FCOM Autoflight p18-37 (DCP knobs, MSP buttons, AP / YD engage logic, PIT / ROL basic modes, VS hold with the pitch wheel,
// ALT hold, altitude preselect ASEL armed white / captured green, flashing red AP after a disconnect, AP / YD not on the ground).
// The flying itself is the sim's autopilot (systems.cfg [AUTOPILOT], make_cfg.py): this module maps the panel to it and writes the FMA:
//   AP      off -> YD on + AP on (FCOM: AP engages both); on -> AP off, YD stays.         YD: off -> on; on -> YD + AP off.
//   HDG     heading select <-> ROL (bank hold, wings level below 6 deg).                  STBY: all modes off -> ROL / PIT (FD off if AP off)
//   VS      hold the present V/S (rounded 100 fpm) <-> PIT; pitch wheel +-100 fpm.          ALT: hold the present altitude <-> PIT
//   pitch wheel in PIT: pitch reference +-; in ALT / ASEL it drops to VS at the present V/S (FCOM).  BANK: reduced bank limit 17 deg.
//   Altitude preselect = slot 1 (ALT knob, shown on the PFDs); the hold target = slot 3 (systems.cfg alt_mode_slot_index = 3: at capture
//   the sim copies slot 1 into slot 3 and watches slot 3, so turning the ALT knob afterwards does not move the held altitude - as the
//   real ALT hold).  ASEL armed (white) while climbing / descending towards the preselect in PIT / VS; ASEL (green) from the sim's capture
//   until settled (+-40 ft, |V/S| < 200 for 2 s), then ALT.
// L:vars out: DO328_FMA_LAT (0 -, 1 ROL, 2 HDG), _LAT_ARM, DO328_FMA_VERT (0 -, 1 PIT, 2 VS, 3 ALT, 4 ASEL), _VERT_ARM (1 = ASEL), DO328_FMA_AP
// (0 off, 1 on, 2 disconnect flashing 5 s - ESTIMATED, 3 TCS held - v0.36), DO328_FD_ON, DO328_AP_IAS_SET / _ALT_SET (knob turned once), DO328_AP_BANK_LO,
// FGP button lights DO328_FGP_LT_<HDG|VS|ALT|BANK|AP|YD|CPL>, DO328_BARO_HPA_<1|2> (BARO ring IN / hPa), DO328_BARO_STD_<1|2> (PUSH STD,
// previous setting kept in DO328_BARO_PREV_<1|2>), DO328_DH_<1|2> (DH / MDA knob), DO328_MDA_<1|2> (DH / MDA ring: 0 DH, 1 MDA);
// v0.68c: DO328_DHV_<1|2> / DO328_MDAV_<1|2> (the DH and MDA values; DH_<i> shows the ring's one), DO328_BARO_SYNC (EFB, see BARO_SYNC).
// FGC power: DC BUS 1 (as the sim's AUTOPILOT circuit, make_cfg.py) - no engage, no lights without it.  CPL: pilot's side always (cross-side coupling not modelled).
// INFERRED: knob acceleration (x5 when turned fast), ALT knob 100 ft / 500 ft fast, ROL wings-level threshold 6 deg, max bank 27 deg.
// v0.23a (the author, first sim test: 'None of the guidance panels are doing anything and the heading bug doesn't seem to work'): two faults.
//   (1) Coherent.call('TRIGGER_KEY_EVENT') / 'apSetAutopilotMode' / 'AP_VS_VAR_SET_ENGLISH' only work after the view has registered the
//       JS_LISTENER_KEYEVENT / JS_LISTENER_AUTOPILOT listeners (msfs-sdk KeyEventManager / APStateManager do that first) - ours never did,
//       so every autopilot command went nowhere.  Single-parameter key events now go through SimVar 'K:' (no listener needed); the
//       two-parameter ones (HEADING_BUG_SET, KOHLSMAN_SET with an index) and the AP mode calls wait for the registered listeners.
//   (2) the panel no longer depends on H events reaching this invisible (NO_TEXTURE) gauge: every FGP click bumps an L:var counter
//       (buttons / push centres L:DO328_FGP_N_<id>, knobs / pitch wheel L:DO328_FGP_K_<id>, make_cfg.py) and poll() turns the counter
//       changes into the same events.  H events still arrive in onH only for the diagnostics counter L:DO328_DBG_HEVT (SystemsHost).
// v0.25 (the author: 'Up next I'd like you to build NAV, approach, and FLCH mode ... point to point flights with radio nav'), FCOM Autoflight
// p22-36: NAV arms VOR (or LOC on a localizer frequency) in white while HDG / ROL keeps flying, captures (green, flashing 5 s) and tracks;
// APP arms LOC (ILS) - after LOC capture GS arms white and captures green, other vertical modes drop - or VOR APP (lateral only, 'VOR');
// FLCH climbs / descends to the preselected altitude at the IAS bug (ASEL captures it).  Cancelling as the FCOM lists: NAV / APP pushed
// again, HDG, STBY, a NAV 1 frequency change, after GS capture any other vertical mode; the pitch wheel does nothing in FLCH / GS.
// The flying is the sim's autopilot again: our capture detector (deviation, closure rate and intercept angle -> lead time, the FCOM's
// 'lateral beam sensor') holds the sim in HDG / ROL until capture, then engages the sim's NAV 1 hold (VOR / LOC / VOR APP) or approach
// hold (ILS: LOC + GS); FLCH = the sim's FLC mode on slot 1.  INFERRED: capture lead law, 5 s capture flash on LOC as on VOR.
// L:vars out added: DO328_FMA_LAT 3 VOR / 4 LOC, _LAT_ARM 3 / 4, _LAT_FL (capture flash), DO328_FMA_VERT 5 FLCH / 6 GS, _VERT_ARM 1 ASEL /
// 2 GS / 3 both; FGP lights NAV / APP / FLCH, STBY lit in basic ROL (FCOM p25).
// v0.27 (FMS first build): DCP FMS button = nav source FMS <-> VOR / LOC per side (L:DO328_NAVSRC_<1|2>, FCOM: the FMS button selects
// the FMS as the PFD's navigation source).  NAV with the pilot's source on FMS arms LNAV (white) and captures it (green, flashing 5 s)
// with the same lead law on the FMS cross-track error; LNAV flies the sim's bank hold with the FMS roll-steering command
// (L:DO328_FMS_BANK_CMD, rate limited 3 deg/s, capped at the BANK limit).  Cancels as NAV: NAV again, HDG, STBY, a source change, and the
// FMS steering going invalid for 3 s (-> ROL).  APP stays radio-only in this build.  FMA LAT / LAT_ARM code 5 = LNAV.
// v0.29 TO / GA (the author: 'We will need to add TO and GA flight director guidance. I believe its 8 degrees nose up and wings level for
// both'; checked against the documents first).  FCOM Autoflight p38 'Go-Around Mode with Wings Level (GA)': GA button on either thrust
// lever handle -> 'all AFCS modes are cancelled, and the autopilot and yaw damper are disengaged. The lateral mode is wings level, the
// vertical mode is 8 deg pitch up on the PFD ... annunciated on the PFD with GA in green color and is cancelled by selecting another
// pitch mode or by pushing the TCS or STBY buttons'; FCOM G/A button: 'a roll and pitch go around (G/A) mode with a preadjusted 8 deg
// pitch attitude, displayed by the F/D'; QRH single-engine go-around 'Rotate to GA-FD bar (initially 8 deg)'.  Take-off: the FCOM only
// lists 'selecting go-around or takeoff reference data (on ground only)' among the mode cancels.  v0.29a (the author's TM page): Training
// Manual 22 4.3.8 'Go-Around (GA) Mode (Wings Level)': 'If go-around is selected with weight-on-wheels, the system assumes the take-off
// mode and T/O is displayed at the top of the PFD'; Fig. 36 shows one 'GA' centred at the top of the PFD; Table 13: pitch up command 8
// deg, wings level 0 deg, pitch limit +-20 deg, pitch rate limit 0.1 g.
//   trigger   L:DO328_TOGA_N click counter (hidden click spot on the slip indicators above the PFDs, make_cfg.py slip_components) and
//             the sim's AUTO_THROTTLE_TO_GA key event (bindable to a throttle button; intercepted in KeyHooks.ts -> requestToga())
//   flying    the sim's pitch hold + bank hold 0.  The pitch command runs from the
//             attitude at the push to 8 deg at the 0.1 g pitch-rate limit (q = 0.1 g / TAS; ~0.9 deg/s at 120 kt) - v0.70: at GA_RATE
//             3 deg/s - and catches up when the pilot rotates faster (INFERRED); on the ground (T/O) it is 8 deg at once.  L:DO328_FD_GA_PITCH = the command for the PFD.
//   FMA       LAT 6 T/O / 7 GA (wings level), VERT 7 T/O / 8 GA - the PFD shows one centred T/O / GA while both axes are in it.  HDG or a NAV / APP capture takes the lateral axis, the vertical TO / GA
//             stays; VS, ALT, FLCH, ASEL / GS capture or the pitch wheel (-> PIT from 8 deg, INFERRED) end the TO / GA mode (lateral ->
//             ROL, still wings level); STBY ends both; TCS ends the pitch part (v0.36).  The PFD draws the FD at 8 deg / 0 deg itself.
// v0.29b (the author: TMJ AFCS 4.3.8.1-3): engage needs the FD system, AHRU and coupled-side MADC valid; RESET by coupling to the cross-side
//   PFD (not modelled: CPL is always the pilot's side), selecting TCS (v0.36), ENGAGING THE AUTOPILOT (-> basic ROL / PIT, or the
//   lateral mode already selected), any other vertical FD mode, FD power-up; DISENGAGE when the FD system, coupled-side AHRU or MADC
//   goes invalid or the AHRUs miscompare.  Modelled validity: FGC power (DC BUS 1) + ESS BUS + CB A16 'FD/AP & DISP CTL 1' + CB A15
//   'ADC 1' (QRH bus list: both ESS); AHRS 1 has no breaker of its own on our panel and no failure yet.
// v0.29c (TMJ AFCS ch. 22, the whole manual): (1) GA disengages the autopilot ONLY - 'The yaw damper remains active' (TMJ 3.8, 3.9.5,
//   4.3; FCOM G/A button 'disconnect both AFCS autopilot servos'; FCOM p38 says AP and YD - the minority, not followed).  (2) 'If only a
//   vertical flight director mode is engaged, then only the vertical portion of go-around is cancelled' - the wings-level lateral GA stays
//   (lateral field GA) until a lateral mode, STBY, the AP or TCS.  (3) NAV / APP on a radio source engages heading select for the
//   intercept: 'the PFD annunciates HDG in green and VOR in white' (4.2.2, 4.2.5; 4.2.1.1).  (4) APP on an ILS arms LOC AND GS at once
//   (4.2.6, Fig. 33: HDG / ALT green, LOC / GS white).  (5) VOR / LOC capture only after 3 s armed (4.2.3.4, 4.2.5.4).  (6) ASEL capture
//   -> ALT at altitude error < 25 ft and rate < 5 ft/s (4.3.4; was 40 ft / 200 fpm for 2 s, INFERRED).  (7) changing the preselect
//   during ASEL capture cancels the capture and ASEL arms again (4.3.4 NOTE) - PIT meanwhile.
// Not followed (FCOM kept): TMJ says heading hold / pitch hold are not annunciated - the FCOM shows ROL / PIT.
// FMS build 3 (2026-10-09; the author: 'VNAV + basic perf', 'Autotune + RNAV approaches'): VNAV (Autoflight p37-38, TMJ AFCS 22-80..22-104,
//   spec_H AF-1..AF-8).  The VNAV button (FMS source on the coupled side + PERF confirmed, else the FMS shows PERF-VNAV UNAVAILABLE)
//   overrides the pitch modes; the FMS (fms/core/Vnav.ts) chooses the submode and its targets, this FGC flies them on the sim autopilot:
//   VFLCH = FLC at the pilot's IAS bug (v1.25; was the FMS speed L:DO328_FMS_SPD - now advisory only, the PFD's hollow magenta bug),
//   VASL / VPTH = VS at the FMS vertical speed,
//   VALT = ALT hold at the FMS target (slot 3).  FMA VERT 9 VFLCH, 10 VASL, 11 VALT, 12 VPTH (green), armed VASL / VPTH / VNAV white
//   (VERT_ARM bits 4 / 8 / 16).  FLCH with VNAV engaged = VFLCH (AF-5); VS / ALT / STBY / GA / GS capture / a nav source change / VNAV
//   again cancel VNAV (from VALT -> PIT, VN-17); the pitch wheel does nothing in VFLCH / VPTH (Autoflight) and leaves VALT.  The sim's
//   altitude arm stays on as a backup only when the FMS target is the preselector.
//   LNAV: roll rate and bank limit from the FMS (3 / 5.5 deg/s, 25 / 30 deg - L:DO328_FMS_ROLL_RATE / _MAX_BANK); a FLY HDG SEL intercept
//   leg drops LNAV to HDG (L:DO328_FMS_HDGSEL_N, LN-8); GA in flight asks the FMS for its missed approach (L:DO328_FMS_GA_N, AP-8).
// v0.53a (the author 2026-10-11: 'LNAV engaging on the takeoff roll instead of getting wings level to 400'; Aviation Week 'Do 328 introduced
//   Primus 2000', as summarised by the author: LNAV armed on the ground does not become active until 400 ft): after a ground phase LNAV stays
//   armed (white) - capture inhibited, the lateral FD stays T/O wings level (or ROL) - until the radio altitude exceeds 400 ft.  The
//   documents agree on the rest: T/O (GA on the ground) resets an LNAV selected before it (FCOM Autoflight p27, TMJ AFCS 4.2.4.2), so the
//   sequence is T/O first, then NAV.  An LNAV still engaged on the ground drops back to armed (INFERRED).  Not in the FCOM / TMJ extracts.
// v0.58 (the author 2026-10-11: FLCH 'wrong FMA / won't engage' from the FGP button; recordings 2026-10-09): the sim converts FLC into ALT
//   hold the moment its ALTITUDE ARM is set - FLCH pushed in ALT at 15,000 ft with 10,000 preselected went FLC -> ALT lock + arm within
//   0.5 s (FMA ASEL), and the sim's ALT hold then flew down at -3,300 fpm, not at the speed; VNAV's VFLCH ping-ponged FLC <-> ALT every
//   1-5 s whenever the FMS target was the preselector.  Now: in FLCH / VFLCH the sim arm stays OFF until the aircraft is within the
//   capture lead (FLC_LEAD: max(250 ft, |V/S| x 0.25 min)), then the arm makes the sim capture (ASEL green -> ALT); an arm left over
//   from VS is cleared before FLC engages (the engage waits for it, at most 1 s); if the sim still drops FLC into ALT far from the
//   preselect within 4 s of the push, FLC is re-engaged (twice at most).  ASEL -> ALT settles on the active altitude slot's target
//   (the capture from FLC holds slot 1; slot 3 kept the old ALT hold value -> ASEL stuck 60 s).  IAS bug (the author's choice, TMJ AFCS
//   ch. 22 IC-800 FLCH: 'when FLCH is engaged, the IAS reference bug on the coupled-side PFD synchronizes to the current aircraft IAS'):
//   pushing FLCH syncs the bug to the present IAS; the IAS knob then sets the target (TMJ 4.3.3 'Manually selecting a new reference
//   ... causes the system to fly this new reference').  VFLCH keeps the FMS speed.
// v0.90 (the author 2026-10-20, KCLE ILS 6L 'issues in the last few hundred feet of the ILS, went missed'; go-ahead for our own laws): the
//   localizer and the glideslope are flown by our laws (IlsLaw.ts) on the sim's bank hold / VS mode - the sim's NAV / approach holds
//   are no longer engaged for a localizer (VOR keeps the sim's NAV hold).  LOC: captured by the same beam sensor (captureDue), FMA
//   LOC; GS: armed with APP on an ILS (white), captured by IlsLaw.gsCaptureDue once the LOC is captured, FMA GS - every cancel and
//   mode rule as before.  L:DO328_APP_SIM = 1: the sim's approach hold as before (fallback, like L:DO328_FLCH_SIM).
// v1.75 (the author 2026-11-15, 'remaining AP modes'): BC, the BANK limit and the YD engage limit to the FCOM / TMJ AFCS text.
//   BC (FCOM Autoflight 'Back Course Mode', TMJ AFCS 4.2.7): set up and flown like a front course localizer - pushed with V/L the
//   coupled side's source and a localizer tuned: BC white + HDG green (HDG flies the intercept), BC green at the capture (flashing 5 s);
//   glideslope capture inhibited; our LOC law on the back course (IlsLaw.bcInputs: course + 180, the localizer signal reversed).
//   Cancelled by BC, NAV, APP, HDG, STBY, GA / T/O, a nav source change on DCP 1 and a retune.  BC with the FMS as the source: no
//   effect (INFERRED - the LOC arm logic needs 'V/L ... selected as the NAV source', TMJ AFCS 4.2.5.1).  Always our law (APP_SIM is
//   the front course fallback only).  FMA code 8 (PfdPage LAT_TXT 'BC').
//   BANK (FCOM 'BANK (Reduced Bank Angle) ... 17 deg when in HDG mode'; TMJ AFCS: 'in the Heading Select mode ... The power up default
//   state is high bank angle limit ... retained in memory for the remainder of the flight'): the 17 deg limit applies to HDG only - LNAV
//   flies the FMS limit, LOC / BC 25 deg, whatever the BANK setting (was: 17 deg in LNAV and LOC too, v0.23 INFERRED).  The sim's max
//   bank index (systems.cfg max_bank 27,17) follows HDG + BANK; the setting goes back to high when the FGC loses power.
//   YD / AP engage (TMJ AFCS Table 3 'Yaw Damper - Maximum Bank Angle Engage Limit +-45 degrees'; the AP needs the YD): the AP / YD
//   buttons do nothing beyond 45 deg of bank.  Ground engagement stays as the FCOM (Autoflight NOTE 2: 'The autopilot and yaw damper
//   cannot be engaged on the ground') - the TMJ (3.8) allows the YD on the ground 'to aid the pilot during takeoff'.
import { CB } from '../shared/Cb';
import { dc, dcOk, num, setL } from '../shared/SimUtil';
import { BANK_LEAD, bankLead, leadParam } from '../shared/BankLead';
import { BARO_SYNC, BRG, PREV, REV, revSrc } from '../shared/LVars';
import { APP_SIM_LV, GSL, GsLaw, ILS_LV, LOCL, bcInputs, gsCaptureDue, gsInputs, locBank, locInputs, vsStep } from './IlsLaw';

/** v0.53a: LNAV armed on the ground captures only above this radio altitude after take-off (Aviation Week via the author) */
export const LNAV_MIN_RA = 400;
/** v0.29: TO / GA pitch attitude, deg nose up (FCOM Autoflight p38, TM 22 Table 13) */
export const GA_PITCH = 8;
/** v0.70 (KDAB 2026-10-14 go-around, hand flown: 'GA didn't command the nose up ... the FD bars stayed level'): the GA command moves
 *  to 8 deg at GA_RATE deg/s - the v0.29a 0.1 g ramp (~0.8 deg/s at 140 kt) was slower than any normal rotation, so the 'never behind
 *  the pilot' catch-up held the bars on the aircraft symbol all the way.  INFERRED rate (agreed with the author). */
export const GA_RATE = 3;
/** v0.29a: the TO / GA pitch command now (v0.70: GA_RATE ramp), deg nose up - drawn by the PFD */
const GA_PITCH_LV = 'L:DO328_FD_GA_PITCH';

const AP_MODE = { Pitch: 1 << 8, Bank: 1 << 23, AltArm: 1 << 5 };
/** v0.58: altitude capture lead (ft) for FLC - the sim's capture is armed only this close to the preselect (it captures at once when armed) */
export const flcLead = (vs: number): number => Math.max(250, Math.abs(vs) * 0.25);
/** v0.70: VALT and the selector guard fly the sim's VS mode with our own altitude law (KDAB flight 2026-10-14: the sim's ALT hold on
 *  slot 3 turned a 2,820 ft target into 2,900 at every engagement; VNAV re-engaged it every ~600 ms for five minutes and the aircraft
 *  hunted at up to +-800 fpm).  K fpm per ft of error (12 s time constant), MAX fpm, RATE fpm/s (command slew, ~0.15 g), DB ft dead
 *  band.  The sim's V/S reference moves in 100 fpm steps (recording: VPTH -1,130 -> VS var -1,100). */
export const VH = { K: 5, MAX: 1000, RATE: 300, DB: 10 };
/** v0.70: preselector maximum - the 35,000 ft ceiling option (FMS core/Perf.ts CEILING; the author 2026-10-14) */
export const ALT_SEL_MAX = 35000;
// v1.23c: under our GS the sim's VS mode watches altitude slot 2, parked far above any approach (the sim's VS mode captures the active
// slot's altitude by itself when its V/S reference points at it, ALTITUDE ARM or not - KMYR 2026-10-25).  Slot 1 = preselect, 3 = ALT hold.
export const GS_SLOT = 2, GS_PARK_FT = 50000;
/** v0.70 HDG flown by us on the sim's bank hold (steerHdg) - the sim's HDG hold is never engaged.  Recordings 2026-10-09 / 10-14: six of
 *  nine engagements of the sim's HDG hold reset its pitch actuator (elevator trim 28 -> 1 % in one frame; nz down to 0.11 g; KDAB
 *  19:57:23 LNAV -> HDG: 0.5 g push, 4,300 fpm dive), its bank hold / NAV / APR engagements never did.  Turn rate = heading error / TAU
 *  (s), at most RATE deg/s; bank for that rate at the present TAS, at most LIM deg (LIM_LO with the BANK button: FCOM Autoflight 27 /
 *  17 deg); roll rate ROLL deg/s.  The law is INFERRED. */
export const HDG_LAW = { TAU: 5, RATE: 3, ROLL: 3, LIM: 27, LIM_LO: 17 };
/** v0.71 FLCH and VFLCH flown by us on the sim's VS mode (KDAB 2026-10-16, 18:12:44: the sim's FLC, coupled to the AP 1 s after FLCH
 *  was pushed at 470 ft, pitched 12.6 -> 6.7 deg in 3 s (0.72 g) with the IAS 2-5 kt ABOVE the bug, then hunted 2,400 - 4,500 fpm for
 *  20 s and sat 7 kt fast for 30 s; 19:09:41 FLC engaged at FL334: -800 -> -2,700 fpm in 7 s, 0.81 g.  The sim's VS mode engaged
 *  without a kick in every recording).  FCOM Autoflight 'Flight Level Change Mode': 'Although the FLCH mode, in the long term, tracks
 *  the reference airspeed, short-term emphasis is on vertical speed' and it 'tries to prevent flying away from the preselected altitude
 *  target ... deceleration rather than descent, even after the vertical speed reaches zero'.
 *  Law (INFERRED): the V/S command starts at the present V/S and moves at  dVS/dt = KE (a - ac) / TV,  ac = -(IAS - target) / TAU,
 *  a = dIAS/dt filtered over TA s, KE = the V/S worth 1 kt/s at the present TAS (TAS ft/s / g x 1.688 x 60 fpm per kt/s - energy
 *  exchange at constant thrust).  The speed correction may cost at most VX fpm of V/S (|ac| <= VX / KE: ~1.2 kt/s at 160 kt TAS,
 *  ~0.5 kt/s at FL350 - the 'short-term emphasis on vertical speed'); the command moves at most RATE fpm/s (0.13 g), never away from
 *  the target altitude, within +-MAX and within LEASH of the actual V/S.  Closed loop  e'' + e'/TV + e/(TAU TV) = 0: wn 0.14 rad/s,
 *  zeta 0.87, ~35 s to settle.  Benched (ap_bench 16, toy energy model, sim VS mode as a 2.5 s lag and as 4 s + 0.5 s dead time):
 *  the KDAB take-off case peaks 9 - 11 kt over the bug (the sim FLC: 18 kt) at <= 0.13 g.  The V/S reference goes to the sim in 100 fpm
 *  steps.  FLCH_SIM_LV = 1: the sim's FLC as before (v0.58 - v0.70).  v0.71b: the sim's altitude capture is armed only inside the
 *  capture lead (flcLead), as for the sim's FLC - armed far, the sim's VS mode dropped into ALT capture at once (see flcEngage). */
export const FLCH_LAW = { TAU: 12, TV: 4, TA: 1.0, VX: 1000, RATE: 250, MAX: 6000, LEASH: 1500, OV: 2, OVX: 1000, OVDB: 150 };
/** v1.92k FLCH overdrive (s5 flight 2026-11-18: FLCH at lift-off, IAS 12 kt over the bug, then 8 kt under it as the command came back
 *  down): the sim's VS mode follows a higher reference in ~0.3 s but a lower one only with a ~6 s lag (+ 0.9 s dead time, fitted to the
 *  s5 recording).  When the law's command is more than OVDB below the actual V/S, the reference sent to the sim is OV times as far below
 *  the actual V/S, at most OVX fpm past the command and never across zero from it; the law's own command (L:DO328_FLCH_CMD) is
 *  unchanged.  Replay of s5: the undershoot -8.9 -> -4.8 kt; symmetric plants (2.5 s; 4 s + 0.5 s) unchanged or better.
 *  FLCH_OV_OFF_LV = 1: off (A/B). */
const FLCH_OV_OFF_LV = 'L:DO328_FLCH_OV_OFF';
export const FLCH_SIM_LV = 'L:DO328_FLCH_SIM';
/** v0.71: our FLCH / VFLCH law's V/S command (fpm) - recorder */
const FLCH_CMD_LV = 'L:DO328_FLCH_CMD';
const w180 = (a: number): number => ((a % 360) + 540) % 360 - 180;
/** v0.65: after a GA push, the sim modes it cancelled may still read on for a frame or two - not a new pitch mode for this long (ms) */
export const GA_GRACE = 1500;
const FMS = { VALID: 'L:DO328_FMS_VALID', BANK: 'L:DO328_FMS_BANK_CMD', XTK: 'L:DO328_FMS_XTK', DTK: 'L:DO328_FMS_DTK', HDG_LEG: 'L:DO328_FMS_HDG_LEG', DIR_LEG: 'L:DO328_FMS_DIR_LEG',
  VN_AVAIL: 'L:DO328_FMS_VN_AVAIL', VN_MODE: 'L:DO328_FMS_VN_MODE', VN_ARM: 'L:DO328_FMS_VN_ARM', VN_TGT: 'L:DO328_FMS_VN_TGT', VN_VS: 'L:DO328_FMS_VN_VS',
  SPD: 'L:DO328_FMS_SPD', ROLL_RATE: 'L:DO328_FMS_ROLL_RATE', MAX_BANK: 'L:DO328_FMS_MAX_BANK', HDGSEL_N: 'L:DO328_FMS_HDGSEL_N', GA_N: 'L:DO328_FMS_GA_N' } as const;
/** FMS build 3: VNAV engaged (FGC -> FMS), FLCH presses with VNAV, VNAV pressed without PERF (FMS message) */
export const VNAV_LV = { ON: 'L:DO328_VNAV_ON', FLCH_N: 'L:DO328_VNAV_FLCH_N', UNAVAIL_N: 'L:DO328_VNAV_UNAVAIL_N' } as const;
const NAVSRC = (i: number): string => `L:DO328_NAVSRC_${i}`;
/** v0.68c (the author: 'Unable to scroll minimums past 2500'): DH and MDA are separate values - FCOM Autoflight p19 'Settable ranges: DH 10 -
 *  2 500 feet, MDA 10 - 16 000 feet', 'Selecting either position on the DH/MDA switch displays the last set value', PUSH PRE 'DH 200 feet,
 *  MDA 1 500 feet'.  L:DO328_DH_<i> stays the value shown / used (PFD, AuralLogic, EGPWS); the two stored values are DHV / MDAV.
 *  Turning below 10 ft still gives 0 = no minimums (dashes) - a sim allowance, the real knob stops at 10. */
export const MINS = { DH_MAX: 2500, MDA_MAX: 16000, DH_PRE: 200, MDA_PRE: 1500,
  DH: (i: number): string => `L:DO328_DH_${i}`, MDA: (i: number): string => `L:DO328_MDA_${i}`,
  DHV: (i: number): string => `L:DO328_DHV_${i}`, MDAV: (i: number): string => `L:DO328_MDAV_${i}` };
/** v0.68c (the author: 'an option to sync CA and FO or vise versa in the EFB for altimeter settings and minimums') - a sim option, not a
 *  328JET function: 0 off, 1 from the captain, 2 from the F/O (EFB Settings > Aircraft; kept in DataStorage BARO_SYNC_KEY).  Choosing a
 *  side copies that side's baro (setting, IN / hPa, STD) and minimums (DH / MDA ring and both values) to the other; while it is on,
 *  either side's knobs and rings set both sides (shared/LVars BARO_SYNC). */
const BARO_SYNC_LV = BARO_SYNC.LV, BARO_SYNC_KEY = BARO_SYNC.KEY;
const sgetAp = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
const CO = { key: false, ap: false, asked: false };          // Coherent view listeners registered (v0.23a)
const K = (key: string, v0 = 0, v1 = 0): void => {
  if (v1 !== 0 && CO.key) { Coherent.call('TRIGGER_KEY_EVENT', key, true, v0, v1, 0); return; }
  SimVar.SetSimVarValue(`K:${key}`, 'number', v0);
};
const apMode = (flag: number, on: boolean): void => { if (CO.ap) { Coherent.call('apSetAutopilotMode', flag, on ? 1 : 0); } };
function listeners(): void {
  if (CO.asked) { return; }
  CO.asked = true;
  try { RegisterViewListener('JS_LISTENER_KEYEVENT', () => { CO.key = true; }); } catch (e) { console.error('[DO328 AP] key listener', e); }
  try { RegisterViewListener('JS_LISTENER_AUTOPILOT', () => { CO.ap = true; }); } catch (e) { console.error('[DO328 AP] ap listener', e); }
}
// v0.23a: FGP click counters (make_cfg.py fgp_components) -> events
const FGP_BTN: Record<string, string> = { FMT_L: 'FMT_L', VL_L: 'VL_L', BRG1_L: 'BRG1_L', MLS_L: 'MLS_L', BRG2_L: 'BRG2_L', FMS_L: 'FMS_L',
  HDG: 'HDG', NAV: 'NAV', APP: 'APP', BC: 'BC', BANK: 'BANK', STBY: 'STBY', FLCH: 'FLCH', VS: 'VS', ALTSEL: 'ALT', VNAV: 'VNAV', AP: 'AP', YD: 'YD',
  CPL: 'CPL', FMT_R: 'FMT_R', VL_R: 'VL_R', BRG1_R: 'BRG1_R', MLS_R: 'MLS_R', BRG2_R: 'BRG2_R', FMS_R: 'FMS_R',
  CRS_L_P: 'CRS1_DIR', HDG_L_P: 'HDG_SYNC', CRS_R_P: 'CRS2_DIR', HDG_R_P: 'HDG_SYNC', DH_L_P: 'DH1_PRE', BARO_L_P: 'BARO1_STD',
  DH_R_P: 'DH2_PRE', BARO_R_P: 'BARO2_STD' };
const FGP_KNOB: Record<string, [string, string]> = { CRS_L: ['CRS1_INC', 'CRS1_DEC'], IAS: ['IAS_INC', 'IAS_DEC'], HDG_L: ['HDG_INC', 'HDG_DEC'],
  CRS_R: ['CRS2_INC', 'CRS2_DEC'], ALT: ['ALT_INC', 'ALT_DEC'], HDG_R: ['HDG_INC', 'HDG_DEC'], DH_L: ['DH1_INC', 'DH1_DEC'],
  BARO_L: ['BARO1_INC', 'BARO1_DEC'], DH_R: ['DH2_INC', 'DH2_DEC'], BARO_R: ['BARO2_INC', 'BARO2_DEC'], PITCH: ['PITCH_UP', 'PITCH_DN'] };
// v1.33 (KCAE 2026-10-26: VNAV dropped VALT -> VS -1,000 at 10,000 ft and the recording could not say which input did it): the last FGP
// event (code) and an event counter, and why VNAV last went off - recorder columns 'fgp_ev', 'fgp_n', 'vn_off'.  Diagnostics only.
export const FGP_EV_CODE: Record<string, number> = { VNAV: 1, VS: 2, ALT: 3, STBY: 4, FLCH: 5, AP: 6, YD: 7, HDG: 8, NAV: 9, APP: 10,
  PITCH_UP: 11, PITCH_DN: 12, ALT_INC: 13, ALT_DEC: 14, IAS_INC: 15, IAS_DEC: 16, HDG_INC: 17, HDG_DEC: 18, HDG_SYNC: 19, BANK: 20,
  FMS_L: 21, VL_L: 22, CPL: 23, BC: 24 };                                   // anything else 99
export const FGP_EV_LV = { EV: 'L:DO328_DBG_FGP_EV', N: 'L:DO328_DBG_FGP_N' } as const;
export const VNAV_OFF = { VNAV: 1, VS: 2, ALT: 3, STBY: 4, WHEEL: 5, SRC: 6, GS: 7, LOC: 8, PWR: 9, UNAVAIL: 10, TOGA: 11 } as const;
const VNAV_OFF_WHY_LV = 'L:DO328_VNAV_OFF_WHY';
const TCS_MAX = 60000;                // v0.36: TCS hold fail-safe, ms (INFERRED)
const YD_ENG_BANK = 45;               // v1.75: YD maximum bank angle engage limit, deg (TMJ AFCS Table 3 Yaw Channel Operating Limits)
export const AP_LV = {
  LAT: 'L:DO328_FMA_LAT', LAT_ARM: 'L:DO328_FMA_LAT_ARM', VERT: 'L:DO328_FMA_VERT', VERT_ARM: 'L:DO328_FMA_VERT_ARM', AP: 'L:DO328_FMA_AP',
  FD: 'L:DO328_FD_ON', IAS_SET: 'L:DO328_AP_IAS_SET', ALT_SET: 'L:DO328_AP_ALT_SET', BANK_LO: 'L:DO328_AP_BANK_LO', LT: 'L:DO328_FGP_LT_',
  LAT_FL: 'L:DO328_FMA_LAT_FL',
} as const;
/** v0.25: NAV 1 is a localizer (signal, else the frequency: 108.10-111.95 MHz with an odd tenth) */
function navIsLoc(): boolean {
  if (num('NAV HAS NAV:1', 'bool') > 0.5) { return num('NAV HAS LOCALIZER:1', 'bool') > 0.5; }
  const f = num('NAV ACTIVE FREQUENCY:1', 'MHz');
  return f >= 108 && f < 112 && Math.floor(f * 10 + 1e-6) % 2 === 1;
}

export class ApLogic {
  private last: Record<string, number> = {};
  private apWas = false;
  private discT = -1;
  private aselCapT = -1;              // sim altitude capture in progress (ASEL green) since
  private aselCxlT = -1;              // v0.85c: ASEL capture cancelled by a preselect change at (re-captures undone for 3 s)
  private capVsT = -1;                // v0.33c: ASEL capture handed from PIT / TO / GA to the sim's VS mode at (ASEL green meanwhile)
  private settleT = -1;
  private evN = 0;                                                        // v1.33 FGP event counter (diagnostics)
  private ownAltT = -1e9;            // our ALT button engaged altitude hold (not a capture)
  private knobT: Record<string, number[]> = {};
  private fdWant = false;
  private fdT = 0;
  private init = false;
  // v0.25 lateral radio modes: owner button, armed type (3 VOR / 4 LOC / 5 LNAV / 8 BC), engaged type (sim mode commanded), capture detector
  private latSrc: '' | 'NAV' | 'APP' | 'BC' = '';
  private maxBankIdx = -1;                                                 // v1.75: the sim's max bank index last sent (0 27 deg, 1 17 deg)
  private latArm = 0;
  private latEng = 0;
  private engT = 0;
  private navFreq = 0;
  private devPrev = NaN;
  private devT = 0;
  private closure = 0;
  private flashT = -1;
  private wasActive = false;
  private flcSpd = { v: 0, t: -1e9, n: 0 };
  private flcPend: { t: number; spd: number } | null = null;   // v0.58: FLCH pushed, waiting for the sim arm to clear
  private flcEng = { t: -1e9, n: 0 };                          // v0.58: manual FLC engaged at, re-engages after an early sim capture
  // FMS build 3 VNAV: engaged, submode executed last, pilot IAS bug while the FMS speed is in the sim's FLC var, event counters
  private vnav = false;
  private selGuardT = -1;                                                  // v0.69 selector guard holding (ms) or -1
  private sgSide = NaN;                                                    // v0.70 side of the selector: +1 above, -1 below, 0 at it
  private sgArm = false;                                                   // v0.70 the guard wants the sim's capture armed (approaching)
  private vh = { raw: 0, t: -1 };                                          // v0.70 vsLaw: raw V/S command (fpm), last update (ms)
  private hdgOn = false;                                                   // v0.70 HDG select engaged (our law on the sim's bank hold)
  private locArm = { on: false, t: 0, freq: 0 };                           // v0.70 APP pushed in LNAV: LOC / GS armed, LNAV flies on
  private vnExec = 0;
  // v0.90 ILS laws (IlsLaw.ts): our LOC on the bank hold, our GS armed / engaged on the sim's VS mode, signal-loss timers
  private locOwn = false;
  private gs = { arm: false, on: false, lostT: -1 };
  private gsl = new GsLaw();
  private locLostT = -1;
  private vnT = 0;
  private pilotIas = -1;                                                   // v1.25: never set (VFLCH flies the pilot bug) - kept for restoreIas
  private vnBad = -1;
  private hdgSelN = -1;
  // v0.27 LNAV: commanded bank (rate limited), last valid FMS steering time, source at arming
  private lnBank = 0;
  private lnT = 0;
  private lnValidT = 0;
  private hdgArm = false;            // v0.69: HDG pressed in the ground phase - armed until 400 ft RA
  private lnInh = false;             // v0.53a: LNAV capture inhibited (ground phase until 400 ft RA)
  // v0.29 TO / GA: vertical mode (0 none, 1 TO, 2 GA), wings-level lateral still active, request from the key hook
  private ga = 0;
  private gaLat = false;
  private gaKind = 1;                // v0.33c: 1 T/O, 2 GA - the lateral annunciation keeps it after the pitch part ends
  private togaReq = false;
  private gaGs = false;                                                    // v0.71: APR / GS on at the GA push
  private valtSet = true;                                                  // v0.71: VALT annunciated once its target is reached
  private fl = { on: false, engT: -1e9 };                                  // v0.71: FLCH engaged as our law on the sim's VS mode (FLCH_LAW)
  private fll = { t: -1, cmd: 0, ias: 0, acc: 0 };                         // v0.71: FLCH_LAW state (FLCH and VFLCH): last tick ms, V/S command, IAS, dIAS/dt
  private gaT = 0;
  private gaCmd = GA_PITCH;          // v0.29a: present pitch command, deg nose up (0.1 g ramp)
  private gaCmdT = 0;
  private gaEngT = 0;
  private gaLinger = { alt: false, vs: false, flc: false, gs: false };   // v0.65: sim modes on at the GA push (being switched off); v0.71 + gs (APR / GS)
  // v0.36 TCS (touch control steering, either control wheel; mouse hold = L:DO328_YK_TCS_<L|R> 1 while held - make_cfg yoke_components)
  private tcsOn = false;             // held
  private tcsAp = false;             // the AP was engaged at the push: servos released (the sim's AP off), re-engaged at the release
  private tcsT = -1;                 // pushed at
  private tcsStuck = false;          // fail-safe: held longer than TCS_MAX - ignored until the L:var reads 0 again
  private tcsSyncT = -1;             // re-assert the synchronized references once after the re-engage (AUTOPILOT_ON re-syncs the sim's refs)
  private tcsPitT = 0;

  /** v0.29: AUTO_THROTTLE_TO_GA (KeyHooks, called outside update) - handled on the next update */
  public requestToga(): void { this.togaReq = true; }
  /** v0.33: AP DISC (either wheel, or a hardware AUTOPILOT_OFF): cancels the red AP flash once 1 s has passed since the disengage
   *  (Autoflight: 'It can be removed one second after the disengage by pushing the AP DISC button again').  The disengage itself is
   *  done by the click (K:AUTOPILOT_OFF in the model behaviour) */
  public apDiscPressed(now: number): void {
    if (this.tcsOn && this.tcsAp) { this.tcsAp = false; this.discT = now; return; }   // v0.36: AP DISC while TCS is held - stays off
    if (this.discT >= 0 && now - this.discT >= 1000) { this.discT = -1; }
  }
  /** v0.36: manual electric trim while TCS holds the AP's servos released - the AP disengages (TMJ AFCS 3.8); YokeLogic */
  public apTrimDisc(now: number): void { if (this.tcsOn && this.tcsAp) { this.tcsAp = false; this.discT = now; } }
  /** v0.36 TCS - TMJ AFCS 3.9.4: 'When either switch is activated and held ... Aileron and elevator servo clutches disengage; Autopilot pitch
   *  axis memory synchronizes to current aircraft position. When the pilot ... releases the TCS switch, the aileron and elevator clutch
   *  re-engages and the autopilot now holds the new pitch attitude reference ... it has no affect on the autopilot or flight director roll
   *  axis memory.'  Autoflight 'TCS Control Button': synchronizes roll and pitch at the release, VS to the present climb / descent rate,
   *  the speed bug to the present airspeed when pushed (any mode); FLCH: 'When the TCS button is released, the airspeed target is now the
   *  current (IAS) airspeed'; ALT: 'maneuver to a new altitude and then releasing the TCS button'; GA cancelled by TCS; ROL: the bank at
   *  the release is held (> 6 deg, at most 35 deg; wings level below 6); 'TCS annunciation replaces AP on the PFD' (L:DO328_FMA_AP 3).
   *  The released servos are the sim's AP off (no disconnect warning); the YD stays.  VNAV and a captured glideslope keep their own
   *  references.  Fail-safe: a hold longer than 60 s is dropped (a lost mouse release must not leave the AP off - INFERRED). */
  private tcs(now: number): void {
    const raw = num('L:DO328_YK_TCS_L') > 0.5 || num('L:DO328_YK_TCS_R') > 0.5;
    if (!raw) { this.tcsStuck = false; }
    if (raw && this.tcsOn && now - this.tcsT > TCS_MAX) { this.tcsStuck = true; }
    const held = raw && !this.tcsStuck && this.pwr();
    if (held && !this.tcsOn) {
      this.tcsOn = true; this.tcsT = now; this.tcsSyncT = -1;
      this.tcsAp = num('AUTOPILOT MASTER', 'bool') > 0.5;
      if (this.tcsAp) { K('AUTOPILOT_OFF'); }
      const ias = Math.max(80, Math.min(320, Math.round(num('AIRSPEED INDICATED', 'knots'))));
      if (this.vnav && this.pilotIas >= 0) { this.pilotIas = ias; } else { K('AP_SPD_VAR_SET', this.wr('ias', now, ias)); }
      setL(AP_LV.IAS_SET, 1);
      if (this.ga) { this.ga = 0; }                                         // GA -> PIT, synchronized below
    } else if (held && now - this.tcsPitT > 500) {
      this.tcsPitT = now;                                                    // pitch axis memory follows the aircraft while held (PIT)
      if (this.pitMode()) { this.holdPitch(); }
    } else if (!held && this.tcsOn) {
      this.tcsOn = false;
      this.tcsSync(now);
      if (this.tcsAp && !this.onGround() && this.pwr()) { K('AUTOPILOT_ON'); this.tcsSyncT = now; }
      this.tcsAp = false;
    }
    if (this.tcsSyncT >= 0 && now - this.tcsSyncT > 600) { this.tcsSyncT = -1; this.tcsSync(now); }
  }
  /** no vertical mode engaged (PIT): the sim's pitch hold */
  private pitMode(): boolean {
    const vsM = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5, flc = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5;
    return !this.vnav && !vsM && !flc && num('AUTOPILOT ALTITUDE LOCK', 'bool') < 0.5 && !this.gsActive() && !this.ga;
  }
  /** TCS released: the engaged modes take the present values as their references */
  private tcsSync(now: number): void {
    const vsM = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5, flc = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5;
    const gsAct = this.gsActive();
    const altM = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5 && !vsM && !flc && !gsAct;
    if (!this.vnav && !gsAct && this.fl.on) {                                // v0.71 our FLCH: the bug = the present IAS, the law restarts at the present V/S
      const ias = Math.max(80, Math.min(320, Math.round(num('AIRSPEED INDICATED', 'knots'))));
      K('AP_SPD_VAR_SET', this.wr('ias', now, ias)); this.fll.t = -1;
    } else if (!this.vnav && !gsAct) {
      if (altM && this.aselCapT < 0) {
        SimVar.SetSimVarValue('AUTOPILOT ALTITUDE LOCK VAR:3', 'feet', Math.round(num('INDICATED ALTITUDE:1', 'feet') / 10) * 10);
        K('ALTITUDE_SLOT_INDEX_SET', 3); this.ownAltT = now;
      } else if (vsM && this.capVsT < 0) { this.vsHold(now); }
      else if (flc) {
        const ias = Math.max(80, Math.min(320, Math.round(num('AIRSPEED INDICATED', 'knots'))));
        K('AP_SPD_VAR_SET', this.wr('ias', now, ias)); this.flcSpd = { v: ias, t: now, n: 0 };
      } else if (!altM && !vsM && !flc) { this.holdPitch(); }
    }
    if (!this.hdgOn && this.latEng === 0 && !this.gaLat) { this.holdRoll(); }   // ROL; HDG / NAV / LNAV / GA keep their roll memory
  }

  private set(name: string, v: number): void { if (this.last[name] !== v) { this.last[name] = v; setL(name, v); } }
  /** knob step with acceleration: x5 (or the fast step) when 3+ detents arrive within 0.35 s */
  private step(knob: string, slow: number, fast: number, now: number): number {
    const t = (this.knobT[knob] || []).filter(x => now - x < 350); t.push(now); this.knobT[knob] = t;
    return t.length >= 3 ? fast : slow;
  }

  // ---- v0.68c minimums (DH / MDA kept apart) and the captain / F/O baro + minimums sync (see MINS, BARO_SYNC)
  private syncOn(): boolean { return Math.round(num(BARO_SYNC_LV)) > 0; }
  /** side j: the stored value of that reference, and the shown value when the ring is on it */
  private setMins(j: number, mda: boolean, v: number, now: number): void {
    this.wr((mda ? 'mdav' : 'dhv') + j, now, v); setL(mda ? MINS.MDAV(j) : MINS.DHV(j), v);
    if ((num(MINS.MDA(j)) > 0.5) === mda) { setL(MINS.DH(j), v); }
  }
  /** a ring L:var this module wrote: ignore what reads back for a moment (L:var writes may land a frame later) */
  private ringW(lv: string, v: number, now: number): void { setL(lv, v); this.last['_rw' + lv] = now; this.last['_rv' + lv] = v; }
  private ringRd(lv: string, now: number): number { return now - (this.last['_rw' + lv] || 0) < 500 ? this.last['_rv' + lv] : num(lv); }
  /** copy side a's baro and minimums to side b (sync chosen) */
  private copySide(a: number, b: number, now: number): void {
    const std = num(`L:DO328_BARO_STD_${a}`) > 0.5, mb = this.rd('baro' + a, now, () => num(`KOHLSMAN SETTING MB:${a}`, 'millibars'));
    this.ringW(`L:DO328_BARO_HPA_${b}`, num(`L:DO328_BARO_HPA_${a}`) > 0.5 ? 1 : 0, now);
    setL(`L:DO328_BARO_STD_${b}`, std ? 1 : 0); setL(`L:DO328_BARO_PREV_${b}`, num(`L:DO328_BARO_PREV_${a}`));
    if (mb > 700) { K('KOHLSMAN_SET', Math.round(this.wr('baro' + b, now, std ? 1013.25 : mb) * 16), b); }
    const mda = this.ringRd(MINS.MDA(a), now) > 0.5;
    this.ringW(MINS.MDA(b), mda ? 1 : 0, now);
    const dhv = this.rd('dhv' + a, now, () => num(MINS.DHV(a))), mdav = this.rd('mdav' + a, now, () => num(MINS.MDAV(a)));
    this.wr('dhv' + b, now, dhv); this.wr('mdav' + b, now, mdav);
    setL(MINS.DHV(b), dhv); setL(MINS.MDAV(b), mdav); setL(MINS.DH(b), mda ? mdav : dhv);
  }
  /** every tick: the DH / MDA rings (toggled by the model XML) and the sync selection from the EFB */
  private minsTick(now: number): void {
    const L = this.last;
    if (L['_minsInit'] === undefined) {
      L['_minsInit'] = 1;
      // carry the v0.68 single value over: it belongs to the reference the ring shows
      for (const i of [1, 2]) {
        const dh = num(MINS.DH(i)), mda = num(MINS.MDA(i)) > 0.5;
        if (dh > 0 && num(MINS.DHV(i)) === 0 && num(MINS.MDAV(i)) === 0) { setL(mda ? MINS.MDAV(i) : MINS.DHV(i), dh); }
      }
      const st = parseInt(sgetAp(BARO_SYNC_KEY), 10);                    // the EFB choice survives the flight (DataStorage)
      if ((st === 1 || st === 2) && Math.round(num(BARO_SYNC_LV)) === 0) { setL(BARO_SYNC_LV, st); }
      L['_sync'] = 0;
    }
    const sync = Math.round(num(BARO_SYNC_LV));
    if (sync !== L['_sync']) {
      if (sync === 1 || sync === 2) { this.copySide(sync, 3 - sync, now); }
      L['_sync'] = sync;
    }
    for (const i of [1, 2]) {
      const mlv = MINS.MDA(i), mda = this.ringRd(mlv, now) > 0.5, k = '_mdaf' + i;
      if (L[k] !== undefined && (L[k] > 0.5) !== mda) {                // the ring was turned: show the last value set for that reference
        setL(MINS.DH(i), this.rd((mda ? 'mdav' : 'dhv') + i, now, () => num(mda ? MINS.MDAV(i) : MINS.DHV(i))));
        if (sync > 0) {
          const o = 3 - i; this.ringW(MINS.MDA(o), mda ? 1 : 0, now); L['_mdaf' + o] = mda ? 1 : 0;
          setL(MINS.DH(o), this.rd((mda ? 'mdav' : 'dhv') + o, now, () => num(mda ? MINS.MDAV(o) : MINS.DHV(o))));
        }
      }
      L[k] = mda ? 1 : 0;
      const hlv = `L:DO328_BARO_HPA_${i}`, hpa = this.ringRd(hlv, now) > 0.5, hk = '_hpa' + i;
      if (L[hk] !== undefined && (L[hk] > 0.5) !== hpa && sync > 0) {
        const o = 3 - i; this.ringW(`L:DO328_BARO_HPA_${o}`, hpa ? 1 : 0, now); L['_hpa' + o] = hpa ? 1 : 0;
      }
      L[hk] = hpa ? 1 : 0;
    }
  }

  /** v0.90: a glideslope is flown - the sim's (APP_SIM fallback) or ours */
  private gsActive(): boolean { return this.gs.on || num('AUTOPILOT GLIDESLOPE ACTIVE', 'bool') > 0.5; }
  private appSim(): boolean { return num(APP_SIM_LV) > 0.5; }
  private pwr(): boolean { return dcOk(num('ELECTRICAL BUS VOLTAGE:8', 'volts')); }       // DC BUS 1 = the sim's AUTOPILOT circuit (systems.cfg line LC_AUTOPILOT)
  private onGround(): boolean { return num('SIM ON GROUND', 'bool') > 0.5; }
  private cnt: Record<string, number> | null = null;
  /** v0.23a: value just written by a knob - the sim applies key events / SimVar writes asynchronously, so several detents in one 100 ms
   *  tick would all start from the same old reading and only one would count */
  private pend: Record<string, { v: number; t: number }> = {};
  private rd(key: string, now: number, read: () => number): number { const p = this.pend[key]; return p && now - p.t < 600 ? p.v : read(); }
  private wr(key: string, now: number, v: number): number { this.pend[key] = { v, t: now }; return v; }
  /** v0.23a: click counters -> events (first call only takes the snapshot, so a reload never replays old clicks) */
  private poll(now: number): void {
    const first = this.cnt === null; if (first) { this.cnt = {}; }
    const c = this.cnt as Record<string, number>;
    for (const id of Object.keys(FGP_BTN)) {
      const v = num(`L:DO328_FGP_N_${id}`);
      if (!first && v !== c[id]) { this.onH('DO328_FGP_' + FGP_BTN[id], now); }
      c[id] = v;
    }
    for (const id of Object.keys(FGP_KNOB)) {
      const k = 'k' + id, v = num(`L:DO328_FGP_K_${id}`);
      if (!first && c[k] !== undefined) {
        const d = Math.max(-20, Math.min(20, Math.round(v - c[k])));
        for (let i = 0; i < Math.abs(d); i++) { this.onH('DO328_FGP_' + FGP_KNOB[id][d > 0 ? 0 : 1], now); }
      }
      c[k] = v;
    }
    const tg = num('L:DO328_TOGA_N');                                     // v0.29: slip-indicator click spot
    if (!first && tg !== c['toga']) { this.togaReq = true; }
    c['toga'] = tg;
    // v0.41: SG reversion - 'SG reversionary selection of the SG which is driving the coupled PFD' cancels the selected modes (Autoflight
    // HDG / NAV / APP / VS ... cancel lists); the coupled side is always the pilot's (PFD 1): SG 1 in NORM or 1, SG 2 in position 2.
    // Modelled as a STBY selection (modes -> basic ROL / PIT, the AP stays engaged) - INFERRED.
    const sgc = revSrc(num(REV.SG), 1);
    if (!first && c['sgc'] !== undefined && sgc !== c['sgc']) { this.onH('DO328_FGP_STBY', now); }
    c['sgc'] = sgc;
  }
  /** v0.29: TO / GA - cancel every AFCS mode, AP + YD off, FD on, 8 deg nose up / wings level (FCOM Autoflight p38) */
  private toga(now: number): void {
    if (!this.gaValid()) { return; }                                       // v0.29b: TMJ AFCS 4.3.8.1
    const ap = num('AUTOPILOT MASTER', 'bool') > 0.5, yd = num('AUTOPILOT YAW DAMPER', 'bool') > 0.5;
    // v0.47 Failures app: the coupled side's (pilot's) AHRS or MADC failed - through the reversion selection - disengages the
    // autopilot (TMJ AFCS 4.3.8.3); the disconnect is the normal one (red AP flash)
    if (ap && !this.sensorsValid() && now - (this.last['_sensOffT'] || 0) > 1000) { this.last['_sensOffT'] = now; K('AUTOPILOT_OFF'); }
    this.gaGs = this.gsActive() || num('AUTOPILOT APPROACH HOLD', 'bool') > 0.5;   // v0.71: before cancelNav (v0.90: ours included)
    this.cancelNav(false); this.hdgArm = false; this.fl.on = false;       // v0.71: our FLCH ends (its sim VS mode goes below)
    if (num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
    if (num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5) { K('AP_ALT_HOLD_OFF'); }
    if (num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5) { K('AP_VS_OFF'); }
    this.hdgOff();
    if (ap) { K('AUTOPILOT_OFF'); }
    void yd;                                                               // v0.29c: the YD stays (TMJ AFCS 3.8 / 3.9.5)
    this.vnavOff(false, VNAV_OFF.TOGA);
    // v0.65: the modes being switched off here (the sim may still report them for a frame or two - see update)
    this.gaLinger = { alt: num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5, vs: num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5, flc: num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5,
      gs: this.gaGs };   // v0.71: GA from a coupled ILS (KDAB 2026-10-16 19:26:22: GLIDESLOPE ACTIVE still read on the same tick -> 'GS capture' -> PIT)
    this.ga = this.onGround() ? 1 : 2; this.gaKind = this.ga; this.gaLat = true; this.gaT = now; this.gaCmdT = now; this.gaEngT = now;
    if (this.ga === 2) { setL(FMS.GA_N, num(FMS.GA_N) + 1); }               // FMS: missed approach while MISSED APPR shows (AP-8)
    this.gaCmd = this.ga === 1 ? GA_PITCH : Math.max(-20, Math.min(20, -num('PLANE PITCH DEGREES', 'degrees')));   // TM Table 13: +-20 deg
    this.set(GA_PITCH_LV, Math.round(this.gaCmd * 10) / 10);
    this.gaRefs(); this.fdWant = true; this.aselCapT = -1;
  }
  /** v0.29b: GA engage / stay conditions (TMJ AFCS 4.3.8.1 / 4.3.8.3): FD system (FGC power + CB A16) and coupled-side MADC (ADC 1, A15) */
  private gaValid(): boolean { return this.pwr() && dc('ESS_BUS') && CB.ok('A16') && CB.ok('A15') && this.sensorsValid(); }
  /** v0.47: coupled-side (pilot's) AHRS and MADC valid (SensorPowerLogic: powered, initialized, not failed), through the ATT/HDG and
   *  ADC reversion knobs */
  private sensorsValid(): boolean {
    const at = revSrc(num(REV.ATT), 1), ad = revSrc(num(REV.ADC), 1);
    return num(`L:DO328_AHRS_VALID_${at}`) > 0.5 && num(`L:DO328_ADC_VALID_${ad}`) > 0.5;   // v0.48: valid = powered, initialized, not failed
  }
  /** v0.29a: pitch command -> 8 deg (v0.70: at GA_RATE deg/s - was the 0.1 g pitch-rate limit of TM 22 Table 13); never behind a
   *  pilot rotating faster */
  private gaRamp(now: number): void {
    const dt = Math.max(0, Math.min(0.5, (now - this.gaCmdT) / 1000)); this.gaCmdT = now;
    const r = GA_RATE * dt, pitch = -num('PLANE PITCH DEGREES', 'degrees'), c0 = this.gaCmd;
    this.gaCmd += Math.max(-r, Math.min(r, GA_PITCH - this.gaCmd));
    if (GA_PITCH > this.gaCmd && pitch > this.gaCmd) { this.gaCmd = Math.min(pitch, GA_PITCH); }
    if (GA_PITCH < this.gaCmd && pitch < this.gaCmd) { this.gaCmd = Math.max(pitch, GA_PITCH); }
    this.set(GA_PITCH_LV, Math.round(this.gaCmd * 10) / 10);
    if (Math.abs(this.gaCmd - c0) > 0.01) { SimVar.SetSimVarValue('AUTOPILOT PITCH HOLD REF', 'degrees', -this.gaCmd); }
  }
  /** v0.29: the sim's pitch / bank hold on the TO / GA references (PLANE PITCH DEGREES convention: nose up negative) */
  private gaRefs(): void {
    if (this.ga) { SimVar.SetSimVarValue('AUTOPILOT PITCH HOLD REF', 'degrees', -this.gaCmd); apMode(AP_MODE.Pitch, true); }
    if (this.gaLat) { SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', 0); apMode(AP_MODE.Bank, true); }
  }
  /** v0.85c: TMJ AFCS 4.3.4 NOTE - the preselect changed during the ASEL capture: the sim's altitude arm off FIRST (with it on, the sim
   *  copied the new preselect into its hold slot the same tick and flew to it under an ALT FMA - KCVG-KCLE 2026-10-19, 3,000 -> 2,800 at
   *  -760 fpm), then ALT hold off and PIT at the present attitude; ASEL re-arms white and captures the new preselect through the usual
   *  lead; a re-capture by the sim within 3 s is undone again (update) */
  private aselCancel(now: number): void {
    apMode(AP_MODE.AltArm, false); K('AP_ALT_HOLD_OFF'); this.holdPitch(); this.aselCapT = -1; this.aselCxlT = now; this.last['_cxlT'] = now;
  }
  private holdPitch(): void { SimVar.SetSimVarValue('AUTOPILOT PITCH HOLD REF', 'degrees', num('PLANE PITCH DEGREES', 'degrees')); apMode(AP_MODE.Pitch, true); }
  private holdRoll(): void {
    const b = num('PLANE BANK DEGREES', 'degrees');
    // roll hold above 6 deg, at most 35 deg (Autoflight 'Roll Hold Mode': released / engaged beyond 35 deg -> rolls to 35 deg)
    SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', Math.abs(b) < 6 ? 0 : Math.max(-35, Math.min(35, b))); apMode(AP_MODE.Bank, true);
  }
  /** v0.58: the sim's FLC at speed spd on altitude slot 1 (the IAS re-sent in case the sim syncs its FLC target) */
  private engageFlc(spd: number, now: number): void {
    K('AP_SPD_VAR_SET', spd); K('ALTITUDE_SLOT_INDEX_SET', 1); K('FLIGHT_LEVEL_CHANGE_ON'); K('AP_SPD_VAR_SET', spd);
    this.flcSpd = { v: spd, t: now, n: 0 };
  }
  private vsHold(now: number): void {
    const vs = Math.round(num('VERTICAL SPEED', 'feet per minute') / 100) * 100;
    if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, vs); }
    K('AP_VS_VAR_SET_ENGLISH', vs);
    K('ALTITUDE_SLOT_INDEX_SET', 1);
    K('AP_VS_ON');
    K('AP_VS_VAR_SET_ENGLISH', vs);
    this.aselCapT = -1; this.fdWant = true; void now;
  }
  /** v0.25: NAV / APP armed by a button; the sim stays in HDG / ROL until capture() */
  private arm(src: 'NAV' | 'APP' | 'BC', now: number): void {
    const lnav = src === 'NAV' && num(NAVSRC(1)) > 0.5;
    this.latSrc = src; this.latArm = src === 'BC' ? 8 : lnav ? 5 : navIsLoc() ? 4 : 3; this.latEng = 0; this.engT = now; this.wasActive = false; this.lnValidT = now;
    this.gs.arm = src === 'APP' && this.latArm === 4 && !this.appSim(); this.gs.on = false;   // v0.90: our GS armed with the LOC (TMJ AFCS 4.2.6)
    if (!lnav && !this.hdgOn) { this.hdgEngage(now); }                     // v0.29c: HDG flies the intercept (TMJ AFCS 4.2.2)
    this.navFreq = num('NAV ACTIVE FREQUENCY:1', 'MHz'); this.devPrev = NaN; this.closure = 0; this.fdWant = true;
  }
  /** v0.25: drop NAV / APP (armed or engaged); toRoll: back to ROL when no heading select is left.  v0.90: vertNext - another vertical
   *  mode engages right after (VS / ALT / FLCH after the GS capture): our GS leaves the sim's VS mode to it instead of PIT */
  private cancelNav(toRoll: boolean, vertNext = false): void {
    const gs = num('AUTOPILOT GLIDESLOPE ACTIVE', 'bool') > 0.5, gsOwn = this.gs.on;
    this.gs = { arm: false, on: false, lostT: -1 }; this.locOwn = false; this.locLostT = -1;
    if (num('AUTOPILOT APPROACH HOLD', 'bool') > 0.5) { K('AP_APR_HOLD_OFF'); }
    if (num('AUTOPILOT NAV1 LOCK', 'bool') > 0.5) { K('AP_NAV1_HOLD_OFF'); }
    const had = this.latEng > 0 && this.wasActive;
    this.locArm.on = false;
    if (this.latEng === 5) { this.lnBank = 0; }
    this.latSrc = ''; this.latArm = 0; this.latEng = 0; this.wasActive = false; this.flashT = -1;
    if (toRoll && had && !this.hdgOn) { this.holdRoll(); }
    if (gs) { this.holdPitch(); }
    if (gsOwn && !vertNext) { if (num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5) { K('AP_VS_OFF'); } this.holdPitch(); }   // v0.90: our GS -> PIT
  }
  /** v0.25: lateral beam sensor (INFERRED law): capture when the deviation closes within the lead time for the turn onto the course */
  private captureDue(now: number): boolean {
    if (num('NAV HAS NAV:1', 'bool') < 0.5) { this.devPrev = NaN; return false; }
    const dev = Math.abs(Math.max(-1, Math.min(1, num('NAV CDI:1', 'number') / 127)));
    const dt = (now - this.devT) / 1000;
    if (!isNaN(this.devPrev) && dt > 0.05 && dt < 2) { this.closure += ((this.devPrev - dev) / dt - this.closure) * Math.min(1, dt / 0.8); }
    if (isNaN(this.devPrev) || dt >= 0.05) { this.devPrev = dev; this.devT = now; }
    const crs = num('NAV OBS:1', 'degrees'), hdg = num('PLANE HEADING DEGREES MAGNETIC', 'degrees');
    let cut = Math.abs((((crs - hdg) % 360) + 540) % 360 - 180);            // intercept angle
    if (cut > 90) { cut = 180 - cut; }                                         // flying the reciprocal: the turn is the same size
    if (dev < 0.08 && cut < 30) { return true; }                              // on the course already
    if (dev < 0.25 && cut < 10) { return true; }
    // v0.85c (KCLE ILS 2026-10-19: 38 deg cut at 178 kt, captured at 77 % of full scale with the old 8.3 s lead, the sim's approach hold
    // took ~18 s for the turn (~2 deg/s, not 3) and overshot to 41 % on the other side): half the turn time at the 2 deg/s the sim
    // actually turns + 3 s roll-in (38 deg -> 12.5 s; 10 deg -> 5.5 s).  ESTIMATED - A/B on the next ILS.  Was cut / 3 x 0.5 + 2 s.
    // v0.90: our LOC law shapes its own intercept (at most LOCL.CUT off the course, IlsLaw) - captured earlier, a 38 deg cut ~18 s out
    // (ils_bench: the 10-19b 38 deg / 178 kt capture overshot 0.47 dot with the lead above)
    // v1.24d: also LOC armed over LNAV (locArm, latArm 5) - locCapture hands it to our LOC law the same way
    // v1.75: BC always on our law (back course inputs, IlsLaw.bcInputs; the radial error reads near 0 on the back side as on the front)
    const bc = this.latArm === 8, own = bc || ((this.latArm === 4 || this.locArm.on) && !this.appSim());
    const lead = own ? Math.max(4, Math.min(30, cut / 2.5 + 3)) : Math.max(2, Math.min(30, cut / 4 + 3));
    // v1.24d (the author, KMYR ILS 36 2026-10-25: 'a messy capture on the loc'): a 45 deg cut at 146 kt ~4.7 NM from the threshold - the needle
    // only came off the stop 1,570 ft from the course, captured at 1,189 ft (75 % of full scale), the turn needs ~2,500 -> 990 ft (70 %)
    // through the course.  The ILS receiver's deviation goes on past the needle's stop (DDM to ~2.6 x full scale), so our LOC law's
    // capture also runs on the cross-track from the radial error (IlsLaw.locInputs, as the law flies it) and the ground track: time to
    // the course at the closure V sin(cut) < the same lead.  Within 7 deg of the course (~2.6 x full scale of a 5 deg wide localizer).
    // locsim.py (the recorded overshoot reproduced, 972 vs 988 ft): <= 30 ft at 120 - 146 kt, ~50 ft at 180 kt for 10 - 90 deg cuts.
    const reAbs = Math.abs(num('NAV RADIAL ERROR:1', 'degrees')), reOff = bc ? Math.min(reAbs, 180 - reAbs) : reAbs;   // v1.75 BC: either reading
    if (own && num('NAV HAS LOCALIZER:1', 'bool') > 0.5 && reOff <= 7) {
      const x = bc ? bcInputs() : locInputs(), tc = w180(x.trkDeg - x.crsDeg);  // + = track right of the course
      const vc = Math.max(0, num('GPS GROUND SPEED', 'knots')) * 1.68781 * Math.abs(Math.sin(tc * Math.PI / 180));   // ft/s
      const lx = Math.max(4, Math.min(30, Math.abs(tc) / 2.5 + 3));
      this.set(ILS_LV.LOC_XTK, Math.round(x.xtkFt));                          // recorder: the cross-track while armed too
      if (Math.abs(tc) < 90 && x.xtkFt * tc < 0 && vc > 5 && Math.abs(x.xtkFt) / vc < lx) { return true; }
    }
    return dev < 0.95 && this.closure > 0.002 && dev / this.closure < lead;
  }
  /** v0.27: LNAV capture - same lead law on the FMS cross-track error (2.5 NM = 'full scale' for the closure filter) */
  private lnavDue(now: number): boolean {
    if (num(FMS.VALID) < 0.5) { this.devPrev = NaN; return false; }
    if (num(FMS.HDG_LEG) > 0.5) { return true; }                               // heading / vector leg: fly it at once
    // v0.70 (KDAB 18:38, the author: 'lnav not capturing after direct to then switching from hdg ... it just took a while' - 12 s, 0.39 ->
    // 0.10 NM): a direct-to path starts at the aircraft - within 1 NM of it LNAV captures at once and its roll steering joins it
    if (num(FMS.DIR_LEG) > 0.5 && Math.abs(num(FMS.XTK)) < 1.0) { return true; }
    const dev = Math.min(1, Math.abs(num(FMS.XTK)) / 2.5);
    const dt = (now - this.devT) / 1000;
    if (!isNaN(this.devPrev) && dt > 0.05 && dt < 2) { this.closure += ((this.devPrev - dev) / dt - this.closure) * Math.min(1, dt / 0.8); }
    if (isNaN(this.devPrev) || dt >= 0.05) { this.devPrev = dev; this.devT = now; }
    let cut = Math.abs((((num(FMS.DTK) - num('GPS GROUND MAGNETIC TRACK', 'degrees')) % 360) + 540) % 360 - 180);
    if (cut > 90) { return false; }                                            // flying away from the track: stays armed
    if (dev < 0.04) { return true; }                                           // within 0.1 NM
    if (dev < 0.1 && cut < 15) { return true; }
    const lead = Math.max(2, Math.min(25, cut / 3 * 0.5 + 2));
    return dev < 0.99 && this.closure > 0.0005 && dev / this.closure < lead;
  }
  private capture(now: number): void {
    if (this.latArm === 5) {                                                   // v0.27 LNAV: the sim's bank hold, steered from update()
      const fromHdg = this.hdgOn; this.hdgOff();                           // v0.70: from our HDG the commanded bank carries on
      if (num('AUTOPILOT NAV1 LOCK', 'bool') > 0.5) { K('AP_NAV1_HOLD_OFF'); }
      if (!fromHdg) { this.lnBank = num('PLANE BANK DEGREES', 'degrees'); } this.lnT = now; this.lnValidT = now;
      // v0.71: on a direct-to the FMS rebuilds it from the present position / track (Fms.reanchorDirect - the KDAB 18:14 handoff)
      if (num(FMS.DIR_LEG) > 0.5) { setL('L:DO328_FMS_DIR_RE_N', num('L:DO328_FMS_DIR_RE_N') + 1); }
      SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', this.lnBank); apMode(AP_MODE.Bank, true);
      this.latEng = 5; this.engT = now; return;
    }
    if (num('GPS DRIVES NAV1', 'bool') > 0.5) { K('TOGGLE_GPS_DRIVES_NAV1'); }
    K('AP_NAV_SELECT_SET', 1);
    if ((this.latArm === 4 && !this.appSim()) || this.latArm === 8) {     // v0.90: our LOC law on the sim's bank hold (IlsLaw); v1.75 + BC
      this.hdgOff();
      if (num('AUTOPILOT NAV1 LOCK', 'bool') > 0.5) { K('AP_NAV1_HOLD_OFF'); }
      if (num('AUTOPILOT APPROACH HOLD', 'bool') > 0.5) { K('AP_APR_HOLD_OFF'); }
      this.lnBank = num('PLANE BANK DEGREES', 'degrees'); this.lnT = now;     // from the bank flown now (HDG / LNAV / ROL alike)
      SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', Math.round(this.lnBank * 10) / 10); apMode(AP_MODE.Bank, true);
      this.locOwn = true; this.locLostT = -1; this.latEng = this.latArm; this.engT = now; return;
    }
    this.hdgOff();                                                           // v0.70: the sim's NAV / APR hold takes over from our HDG
    if (this.latSrc === 'APP' && this.latArm === 4) { K('AP_APR_HOLD_ON'); } else { K('AP_NAV1_HOLD_ON'); }
    this.latEng = this.latArm; this.engT = now;
  }

  /** v0.70: LOC captured from LNAV (APP armed over LNAV): nav source 1 -> LOC, the sim's approach hold from the bank hold (that hand-over
   *  never kicked the pitch channel in the recordings), FMA LOC green / GS white.  VNAV ends with its sim mode left running (VPTH -> VS at
   *  the path's V/S, VALT -> VS hold, VFLCH -> FLCH; the FMA shows that basic mode) until the glideslope captures - no mode change on the
   *  sim at the capture.  INFERRED. */
  private locCapture(now: number): void {
    this.locArm.on = false;
    const vflch = this.vnav && this.vnExec === 2 && !this.flcSim();
    if (this.vnav) { this.vnavOff(false, VNAV_OFF.LOC); }
    if (vflch) { this.fl = { on: true, engT: now }; }                      // v0.71: VFLCH on our law -> FLCH (the law carries on, the pilot's bug)
    this.latEng = 0; this.wasActive = false; this.flashT = -1;
    setL(NAVSRC(1), 0); setL(PREV.ON(1), 0);                          // v0.72: the previewed source replaces the FMS display (FCOM p. 32)
    this.latSrc = 'APP'; this.latArm = 4; this.navFreq = num('NAV ACTIVE FREQUENCY:1', 'MHz');
    this.gs = { arm: !this.appSim(), on: false, lostT: -1 };               // v0.90: our GS stays armed
    this.capture(now);
  }
  /** VNAV off (AF-4); toPit: from VALT the FD goes to PIT (VN-17); why: VNAV_OFF code (recorder) */
  private vnavOff(toPit: boolean, why: number): void {
    if (!this.vnav) { return; }
    const ex = this.vnExec;
    this.set(VNAV_OFF_WHY_LV, why);                                         // v1.33 diagnostics (recorder 'vn_off', VNAV_OFF codes)
    this.vnav = false; this.vnExec = 0; setL(VNAV_LV.ON, 0); this.set('L:DO328_VNAV_SIMCAP', 0);
    this.restoreIas();
    if (toPit) {
      if (num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
      if (num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5) { K('AP_VS_OFF'); }
      if (num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5) { K('AP_ALT_HOLD_OFF'); }
      this.holdPitch();
    }
    void ex;
  }
  private restoreIas(): void {
    if (this.pilotIas > 0) { K('AP_SPD_VAR_SET', Math.round(this.pilotIas)); this.wr('ias', Date.now(), Math.round(this.pilotIas)); }
    this.pilotIas = -1;
  }
  /** the FMS submode on the sim autopilot (VFLCH FLC / VASL VPTH VS / VALT ALT hold) */
  private execVnav(now: number, req: number): void {
    const flc = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5, vsM = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5;
    const rawAlt = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5, altM = rawAlt && !vsM && !flc;
    const tgt = num(FMS.VN_TGT), sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), selTgt = Math.abs(tgt - sel) < 30;
    const busy = now - this.vnT < 600;                                     // the sim needs a moment after a mode command
    // v0.58: inside the FLC capture lead of the preselector (there the sim may capture from FLC; outside, its arm stays off in VFLCH)
    const near = Math.abs(sel - num('INDICATED ALTITUDE:1', 'feet')) < flcLead(num('VERTICAL SPEED', 'feet per minute'));
    if (req !== this.vnExec) { this.vnExec = req; this.vnT = 0; }
    // v1.25 (the author 2026-10-25: 'When vnav is engaged it'll show the hollow magenta bug with whatever speed is programmed. But it's up to
    // the pilot to match it with the normal cyan bug. So us being able to couple to a vnav speed right now is incorrect it's just more of
    // an advisory'): VFLCH flies the pilot's IAS bug (cyan), as FLCH; the FMS speed (L:DO328_FMS_SPD) is only the PFD's magenta bug.
    // An IAS bug never set (amber dashes) syncs to the present airspeed when VFLCH flies, as the FLCH push does (INFERRED).
    if (req === 2 && num(AP_LV.IAS_SET) < 0.5) {
      const s = this.wr('ias', now, Math.max(80, Math.min(320, Math.round(num('AIRSPEED INDICATED', 'knots'))))); K('AP_SPD_VAR_SET', s); setL(AP_LV.IAS_SET, 1);
    }
    if (req === 2 && !this.flcSim()) {                                      // VFLCH, v0.71: our law on the sim's VS mode (FLCH_LAW)
      const spd = this.rd('ias', now, () => num('AUTOPILOT AIRSPEED HOLD VAR', 'knots'));   // v1.25: the pilot's bug (as flcFly)
      const v = this.flcRef(this.flcLaw(now, spd > 60 ? spd : num('AIRSPEED INDICATED', 'knots'), tgt));   // v1.92k: overdrive (flcRef)
      // v0.71b: the sim's VS mode captures at once when armed far from the preselect (see flcEngage) - the arm off outside the lead
      const armNow = num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5;
      if (armNow && !near && now - (this.last['_vnArmT'] || 0) > 500) { this.last['_vnArmT'] = now; apMode(AP_MODE.AltArm, false); }
      if (!vsM && !busy) {
        this.vnT = now;
        if (flc) { K('FLIGHT_LEVEL_CHANGE_OFF'); } if (rawAlt) { K('AP_ALT_HOLD_OFF'); }
        if (!(armNow && !near)) {                                           // engage once the arm is off (a later tick)
          if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); }
          K('AP_VS_VAR_SET_ENGLISH', v); K('ALTITUDE_SLOT_INDEX_SET', 1); K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', v);
        }
      } else if (vsM && Math.abs(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute') - v) >= 50 && now - (this.last['_vnVsT'] || 0) > 250) {
        this.last['_vnVsT'] = now; if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); } K('AP_VS_VAR_SET_ENGLISH', v);
      }
    } else if (req === 2) {                                                 // VFLCH on the sim's FLC (FLCH_SIM_LV) - v1.25: at the pilot's bug
      if (!flc && !busy) {
        this.vnT = now;
        if (vsM) { K('AP_VS_OFF'); } if (rawAlt) { K('AP_ALT_HOLD_OFF'); }
        // v0.58: with the sim's altitude arm on, FLC would turn into ALT hold at once - clear it and engage on a later tick
        if (num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5 && !near) { apMode(AP_MODE.AltArm, false); this.last['_vnArmT'] = now; }
        else { K('ALTITUDE_SLOT_INDEX_SET', 1); K('FLIGHT_LEVEL_CHANGE_ON'); }
      }
    } else if (req === 3 || req === 5) {                                    // VASL / VPTH
      const vs = Math.round(num(FMS.VN_VS) / 10) * 10;
      // v0.71b (KDAB 2026-10-16 19:36:36: VPTH captured 1,135 ft early when its reference stepped -1,100 -> -1,700): as VFLCH - the
      // sim's capture arm off outside the capture lead, the VS mode engaged once it is off
      const armNow = num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5;
      if (armNow && !near && now - (this.last['_vnArmT'] || 0) > 500) { this.last['_vnArmT'] = now; apMode(AP_MODE.AltArm, false); }
      if (!vsM && !busy) {
        this.vnT = now;
        if (flc) { K('FLIGHT_LEVEL_CHANGE_OFF'); } if (rawAlt) { K('AP_ALT_HOLD_OFF'); }
        if (!(armNow && !near)) {
          if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, vs); }
          K('AP_VS_VAR_SET_ENGLISH', vs); K('ALTITUDE_SLOT_INDEX_SET', 1); K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', vs);
        }
      } else if (vsM && Math.abs(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute') - vs) >= 50 && now - (this.last['_vnVsT'] || 0) > 250) {
        this.last['_vnVsT'] = now; if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, vs); } K('AP_VS_VAR_SET_ENGLISH', vs);
      }
    } else if (req === 4) {                                                 // VALT
      // v0.70: our altitude law on the sim's VS mode - the sim's ALT hold is no longer engaged by VNAV (it snapped slot-3 targets to the
      // next 100 ft: KDAB 2026-10-14, VALT 2,820 -> 2,900, re-engaged every ~600 ms).  A sim ALT hold already holding the target (its
      // own capture of the selector) is left alone.
      this.altByVs(now, tgt, selTgt);
    }
    if (req !== 2 && this.pilotIas >= 0) { this.restoreIas(); }
    // v0.69 (bust at 10,000 ft, 2026-10-14 recording): the altitude-slot index stayed 3 (the VALT target slot) after VALT -> a VS-based
    // submode, so the sim's capture arm watched slot 3 instead of the selector.  The index is the selector's, every tick (v0.70: VALT too).
    if (req >= 2 && req <= 5 && !busy && Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number')) !== 1 && !this.simHolds(tgt) &&
        now - (this.last['_vnSlotT'] || 0) > 1000) { this.last['_vnSlotT'] = now; K('ALTITUDE_SLOT_INDEX_SET', 1); }
    // the sim's own capture only as a backup at the preselector
    // v0.58: in VFLCH (the sim's FLC) only inside the capture lead - armed, the sim captures at once (VFLCH <-> ALT ping-pong, 2026-10-09)
    // v0.70: VALT at the selector too (the sim may take it over with its ALT hold on slot 1); approaching the selector (selector guard)
    // v0.71b: VFLCH (our law or the sim's FLC), VASL and VPTH armed only inside the capture lead - the sim captures at once when armed
    // far (FLCH 2026-10-16 21:41:16: ASEL one second after FLCH with 3,500 ft to go)
    const arm = num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5, want = ((req === 4 || ((req === 2 || req === 3 || req === 5) && near)) && selTgt) || this.sgArm;
    if (arm !== want && now - (this.last['_vnArmT'] || 0) > 2000) { this.last['_vnArmT'] = now; if (want) { K('ALTITUDE_SLOT_INDEX_SET', 1); } apMode(AP_MODE.AltArm, want); }
  }

  /** v0.69 selector guard (the author 2026-10-14: 'went through my selected altitude of 10000', in VNAV).  The recording: the selector turned
   *  down from 13,000 to 10,100 in VALT, then the sim descended at -1,000 fpm in its ALT hold with the slot index left at 3 and the capture
   *  arm on - it never captured the selector, while the FMA showed VALT.  With VNAV engaged the selector is a hard limit (VNAV never flies
   *  through the preselected altitude): towards it inside the capture lead the sim's capture is armed on slot 1 (the selector); moving away
   *  from it by more than 100 ft (a bust) the guard takes ALT hold on the selector until level there (VNAV then follows: simCap -> VALT).
   *  Returns true while it holds the aircraft (execVnav paused).
   *  v0.70 (KDAB 2026-10-14, 20:00:56 and 20:03:00: VALT at 2,820 ft with the selector 1,100 and then 2,700 ft BELOW, the aircraft hunting
   *  at +300 fpm read as 'moving away from the selector' - the guard took the selector and the aircraft descended at up to 1,000 fpm
   *  towards it): a bust is a CROSSING of the selector.  The side the aircraft is on is noted when the selector is set and when VNAV
   *  engages (0 = at it, also once level within 60 ft of it); a bust is more than 100 ft on the other side (from 'at it': more than 100 ft
   *  either way) and moving away at more than 300 fpm.  The guard flies the sim's VS mode back to the selector with our altitude law
   *  (altByVs) and the sim's capture armed on slot 1; it ends once level there with the sim holding it or the FMS targeting it, when the
   *  selector is moved, or after 120 s. */
  private selGuard(now: number, gnd: boolean): boolean {
    this.sgArm = false;
    if (!this.vnav || gnd || num(AP_LV.ALT_SET) < 0.5) { this.selGuardT = -1; this.sgSide = NaN; return false; }
    const sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), h = num('INDICATED ALTITUDE:1', 'feet'), vs = num('VERTICAL SPEED', 'feet per minute');
    const off = h - sel;                                                    // + above the selector
    const moved = Math.abs(sel - (this.last['_sgSel'] ?? sel)) > 1;
    if (moved) { this.last['_sgSelT'] = now; } this.last['_sgSel'] = sel;
    const level = Math.abs(off) < 60 && Math.abs(vs) < 300;
    if (moved || isNaN(this.sgSide)) { this.sgSide = Math.abs(off) < 60 ? 0 : Math.sign(off); }
    if (level) { this.sgSide = 0; }
    if (this.selGuardT >= 0) {
      const held = this.simHolds(sel) || Math.abs(num(FMS.VN_TGT) - sel) < 60;
      if ((level && held) || now - this.selGuardT > 120000 || now - (this.last['_sgSelT'] || 0) < 500) { this.selGuardT = -1; return false; }
      this.altByVs(now, sel, true);
      return true;
    }
    const steady = now - (this.last['_sgSelT'] || 0) > 5000;            // not while the pilot is turning the ALT knob
    const crossed = this.sgSide === 0 ? Math.abs(off) > 100 : off * this.sgSide < -100;
    if (crossed && off * vs > 0 && Math.abs(vs) > 300 && steady) {         // through the selector and moving away: a bust
      this.selGuardT = now; this.vh.t = -1; this.altByVs(now, sel, true); this.set('L:DO328_VNAV_SELGUARD_N', num('L:DO328_VNAV_SELGUARD_N') + 1);
      return true;
    }
    // approaching the selector inside the capture lead: the sim's capture armed on slot 1 (execVnav keeps it on)
    this.sgArm = off * vs < 0 && Math.abs(off) < Math.max(150, Math.abs(vs) * 0.15);
    return false;
  }
  /** v0.70: the sim's ALT hold is on and holds `tgt` (its active slot's target within 30 ft) */
  private simHolds(tgt: number): boolean {
    if (num('AUTOPILOT ALTITUDE LOCK', 'bool') < 0.5 || num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5 || num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5) { return false; }
    const slot = Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number'));
    return Math.abs(num(`AUTOPILOT ALTITUDE LOCK VAR:${slot === 1 || slot === 2 ? slot : 3}`, 'feet') - tgt) <= 30;
  }
  /** v0.70: fly to / hold `tgt` on the sim's VS mode with our altitude law (VALT, selector guard).  A sim ALT hold already holding `tgt`
   *  (its own capture of the selector) is left alone while the aircraft is near it and not drifting off (the recording also showed an
   *  ALT lock reading on while the aircraft climbed away at 300 fpm).  arm: the sim's capture armed on slot 1 (the guard: the sim may
   *  capture the selector on the way back; VALT leaves the arm to execVnav). */
  private altByVs(now: number, tgt: number, arm: boolean): void {
    const flc = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5, vsM = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5;
    const rawAlt = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5;
    const h = num('INDICATED ALTITUDE:1', 'feet'), vs = num('VERTICAL SPEED', 'feet per minute'), e = h - tgt;
    // v0.71b: also while the sim's own capture of `tgt` is still closing on it (KDAB 2026-10-16 22:14:14: the sim began its capture of
    // the 9,000 ft selector 431 ft above it - taken over at once, the VS law and the sim's capture would trade the aircraft every 600 ms)
    const closing = e * vs < 0 && Math.abs(e) < 1500;
    if (this.simHolds(tgt) && (Math.abs(e) < 150 || closing) && !(Math.abs(e) > 60 && e * vs > 0 && Math.abs(vs) > 200)) { this.vh.t = -1; return; }
    const v = this.vsLaw(now, tgt, h, vs);
    if (!vsM) {
      if (now - (this.last['_vhEngT'] ?? -1e9) > 600) {                  // the sim needs a moment after a mode command
        this.last['_vhEngT'] = now;
        if (flc) { K('FLIGHT_LEVEL_CHANGE_OFF'); } if (rawAlt) { K('AP_ALT_HOLD_OFF'); }
        if (!arm && num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5) { apMode(AP_MODE.AltArm, false); this.last['_vnArmT'] = now; }
        if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); }
        K('AP_VS_VAR_SET_ENGLISH', v); K('ALTITUDE_SLOT_INDEX_SET', 1); K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', v);
      }
    } else if (Math.abs(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute') - v) >= 50 && now - (this.last['_vhVsT'] ?? -1e9) > 250) {
      this.last['_vhVsT'] = now; if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); } K('AP_VS_VAR_SET_ENGLISH', v);
    }
    if (arm && now - (this.last['_sgArmT'] ?? -1e9) > 1000) {
      const slot = Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number')), on = num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5;
      if (slot !== 1 || !on) { this.last['_sgArmT'] = now; if (slot !== 1) { K('ALTITUDE_SLOT_INDEX_SET', 1); } if (!on) { apMode(AP_MODE.AltArm, true); } }
    }
  }
  /** v0.70: V/S (fpm, 100 fpm steps) to reach / hold `tgt`: VH.K fpm per ft, at most VH.MAX, slewed at VH.RATE from the present V/S */
  private vsLaw(now: number, tgt: number, h: number, vs: number): number {
    const dt = this.vh.t < 0 || now - this.vh.t > 1000 ? -1 : (now - this.vh.t) / 1000;
    if (dt < 0) { this.vh.raw = Math.max(-4000, Math.min(4000, vs)); }    // (re)start at the present V/S
    this.vh.t = now;
    const err = tgt - h, want = Math.abs(err) < VH.DB ? 0 : Math.max(-VH.MAX, Math.min(VH.MAX, err * VH.K));
    if (dt > 0) { const s = VH.RATE * dt; this.vh.raw += Math.max(-s, Math.min(s, want - this.vh.raw)); }
    const r = Math.round(Math.abs(this.vh.raw) / 100) * 100;
    return r === 0 ? 0 : Math.sign(this.vh.raw) * r;
  }
  /** v0.71: FLCH / VFLCH on the sim's FLC instead of our law (FLCH_SIM_LV) */
  private flcSim(): boolean { return num(FLCH_SIM_LV) > 0.5; }
  /** v0.71 FLCH_LAW: the V/S command (fpm, unrounded) to hold `spd` kt IAS climbing / descending towards `toAlt` ft.  Not called for
   *  more than 1 s (or fll.t = -1): restarts at the present V/S. */
  private flcLaw(now: number, spd: number, toAlt: number): number {
    const L = this.fll, P = FLCH_LAW;
    const ias = num('AIRSPEED INDICATED', 'knots'), vs = num('VERTICAL SPEED', 'feet per minute'), h = num('INDICATED ALTITUDE:1', 'feet');
    const dt = L.t < 0 || now - L.t > 1000 ? -1 : (now - L.t) / 1000;
    L.t = now;
    if (dt < 0) { L.cmd = Math.max(-P.MAX, Math.min(P.MAX, vs)); L.ias = ias; L.acc = 0; }
    let c = L.cmd;
    if (dt > 0) {
      L.acc += ((ias - L.ias) / dt - L.acc) * Math.min(1, dt / P.TA); L.ias = ias;
      const ke = Math.max(80, num('AIRSPEED TRUE', 'knots')) * 1.68781 / 32.174 * 1.68781 * 60;   // fpm per kt/s
      const am = P.VX / ke, ac = Math.max(-am, Math.min(am, -(ias - spd) / P.TAU));
      c += ke * (L.acc - ac) / P.TV * dt;
    }
    // limits: within LEASH of the actual V/S and +-MAX; never away from the target altitude (FCOM: 'deceleration rather than descent')
    let lo = Math.max(-P.MAX, vs - P.LEASH), hi = Math.min(P.MAX, vs + P.LEASH);
    const dir = Math.abs(toAlt - h) < 20 ? 0 : Math.sign(toAlt - h);
    if (dir > 0) { lo = Math.max(lo, 0); hi = Math.max(hi, lo); } else if (dir < 0) { hi = Math.min(hi, 0); lo = Math.min(lo, hi); }
    c = Math.max(lo, Math.min(hi, c));
    const s = dt > 0 ? P.RATE * dt : 0;                                   // everything above at most RATE fpm/s
    L.cmd = dt > 0 ? L.cmd + Math.max(-s, Math.min(s, c - L.cmd)) : L.cmd;
    this.set(FLCH_CMD_LV, Math.round(L.cmd));
    return L.cmd;
  }
  /** v1.92k: the V/S reference for the sim's VS mode from the law's command `c` (FLCH_LAW OV: the downward overdrive), in 100 fpm steps */
  private flcRef(c: number): number {
    const P = FLCH_LAW, vs = num('VERTICAL SPEED', 'feet per minute');
    let w = c;
    if (P.OV > 1 && c < vs - P.OVDB && !(num(FLCH_OV_OFF_LV) > 0.5)) {
      w = Math.max(c - P.OVX, vs + (c - vs) * P.OV, c >= 0 ? 0 : -P.MAX);
    }
    return Math.round(w / 100) * 100;
  }
  /** v0.71: our FLCH (manual): the law's V/S to the sim's VS mode (engaged by the FLCH push; the law never engages it itself) */
  private flcFly(now: number): void {
    const spd = this.rd('ias', now, () => num('AUTOPILOT AIRSPEED HOLD VAR', 'knots'));   // the bug (a knob turn may not have landed yet)
    const v = this.flcRef(this.flcLaw(now, spd, num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet')));   // v1.92k: overdrive (flcRef)
    if (num('AUTOPILOT VERTICAL HOLD', 'bool') < 0.5) { return; }
    if (Math.abs(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute') - v) >= 50 && now - (this.last['_flVsT'] ?? -1e9) > 250) {
      this.last['_flVsT'] = now; if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); } K('AP_VS_VAR_SET_ENGLISH', v);
    }
  }
  /** v0.71: FLCH pushed - our law on the sim's VS mode at `spd` (the synced bug), starting at the present V/S.
   *  v0.71b (KDAB 2026-10-16 second flight, the author: FLCH 'goes right for ASEL' - 'even when the target altitude is 30000 ft above me',
   *  climbing on in a pitch-like mode): with its altitude arm on, the sim's VS mode dropped into an ALT capture far from the preselect
   *  as our law moved the V/S reference (10-16 recording, 19:36:36: VPTH captured 1,135 ft early the moment its reference stepped
   *  -1,100 -> -1,700).  As for the sim's FLC since v0.58: the arm stays OFF outside the capture lead (flcLead) - an arm left from VS
   *  is cleared first and the engagement waits for it (flcPend, at most 1 s); a capture far from the preselect within 4 s of the push
   *  is undone and FLCH engaged again (twice at most). */
  private flcEngage(spd: number, now: number, force = false): void {
    K('AP_SPD_VAR_SET', spd); this.flcSpd = { v: spd, t: now, n: 2 };   // (n 2: no FLC speed re-sends - that is the sim FLC's)
    const far = Math.abs(num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet') - num('INDICATED ALTITUDE:1', 'feet')) >= flcLead(num('VERTICAL SPEED', 'feet per minute'));
    if (!force && far && num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5) {
      apMode(AP_MODE.AltArm, false); this.flcPend = { t: now, spd }; this.aselCapT = -1; this.capVsT = -1; this.fdWant = true; return;
    }
    const vsSim = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5, rawAlt = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5;
    if (num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
    if (rawAlt && !vsSim) { K('AP_ALT_HOLD_OFF'); }                       // ALT hold (under VS the lock is only the armed preselect)
    this.fl = { on: true, engT: now }; this.fll.t = -1;
    const v = Math.round(this.flcLaw(now, spd, num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet')) / 100) * 100;
    if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); }
    K('AP_VS_VAR_SET_ENGLISH', v);
    if (!vsSim) { K('ALTITUDE_SLOT_INDEX_SET', 1); K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', v); }
    this.last['_flVsT'] = now; this.aselCapT = -1; this.capVsT = -1; this.fdWant = true;
  }

  /** H:DO328_FGP_* from the model (make_cfg.py fgp_components) */
  public onH(ev: string, now: number): boolean {
    if (!ev || ev.indexOf('DO328_FGP_') !== 0) { return false; }
    const e = ev.substring(10);
    this.evN++; setL(FGP_EV_LV.EV, FGP_EV_CODE[e] || 99); setL(FGP_EV_LV.N, this.evN);   // v1.33 diagnostics (recorder 'fgp_ev' / 'fgp_n')
    const ap = num('AUTOPILOT MASTER', 'bool') > 0.5, yd = num('AUTOPILOT YAW DAMPER', 'bool') > 0.5;
    // v0.47 Failures app: the coupled side's (pilot's) AHRS or MADC failed - through the reversion selection - disengages the
    // autopilot (TMJ AFCS 4.3.8.3); the disconnect is the normal one (red AP flash)
    if (ap && !this.sensorsValid() && now - (this.last['_sensOffT'] || 0) > 1000) { this.last['_sensOffT'] = now; K('AUTOPILOT_OFF'); }
    // v0.71: FLCH may be our law on the sim's VS mode (fl.on): vsM / flc are the FGC modes, vsSim / flcSim the sim's
    const hdgM = this.hdgOn, vsSim = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5, own = this.fl.on, vsM = vsSim && !own && !this.gs.on;   // v0.70: HDG = our heading law; v0.90: our GS on the sim's VS mode is not VS
    const flcSim = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5, flc = flcSim || own, gsAct = this.gsActive();
    // v0.25c (the author: 'As soon as I hit it [FLCH] the FMA would just go to ASEL. same with vertical speed although I think it may have been
    // working in the background'): the sim reports AUTOPILOT ALTITUDE LOCK as well while VS / FLC fly towards an armed preselect - only a
    // lock without VS / FLC / GS is altitude HOLD
    const rawAlt = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5, altM = rawAlt && !vsSim && !flcSim && !gsAct;
    const pwr = this.pwr();
    // v0.25: after GS capture any other vertical mode cancels the approach (FCOM p32)
    if (gsAct && (e === 'VS' || e === 'ALT' || e === 'FLCH')) { this.cancelNav(true, true); }   // v0.90: the new mode takes the sim's VS mode over
    // FMS build 3: FLCH with VNAV engaged selects VFLCH (AF-5); VS / ALT / STBY cancel VNAV first
    if (this.vnav && e === 'FLCH') { setL(VNAV_LV.FLCH_N, num(VNAV_LV.FLCH_N) + 1); return true; }
    if (this.vnav && (e === 'VS' || e === 'ALT' || e === 'STBY')) { this.vnavOff(false, e === 'VS' ? VNAV_OFF.VS : e === 'ALT' ? VNAV_OFF.ALT : VNAV_OFF.STBY); }
    if (this.flcPend && e !== 'FLCH' && /^(VS|ALT|STBY|VNAV|PITCH_UP|PITCH_DN)$/.test(e)) { this.flcPend = null; }   // v0.58: superseded
    if (/^(VS|ALT|STBY|VNAV)$/.test(e)) { this.flcEng.t = -1e9; }        // v0.58: no FLC re-engage after another vertical mode
    switch (e) {
      case 'VNAV':
        if (this.vnav) { this.vnavOff(true, VNAV_OFF.VNAV); break; }
        if (!pwr) { break; }
        if (num(FMS.VN_AVAIL) < 0.5) { setL(VNAV_LV.UNAVAIL_N, num(VNAV_LV.UNAVAIL_N) + 1); break; }   // PERF-VNAV UNAVAILABLE (VN-4)
        this.vnav = true; this.vnExec = 0; this.vnBad = -1; setL(VNAV_LV.ON, 1); this.fl.on = false;   // v0.71: VNAV takes the sim's VS mode over
        this.ga = 0; this.fdWant = true; this.aselCapT = -1; this.capVsT = -1;
        break;
      case 'AP':
        if (ap) { K('AUTOPILOT_OFF'); break; }
        if (this.onGround() || !pwr) { break; }                                  // FCOM: AP / YD cannot be engaged on the ground
        if (!yd && Math.abs(num('PLANE BANK DEGREES', 'degrees')) > YD_ENG_BANK) { break; }   // v1.75: the AP needs the YD (TMJ AFCS Table 3)
        if (!yd) { K('YAW_DAMPER_ON'); }
        this.ga = 0; this.gaLat = false;                                   // v0.29b: engaging the AP resets T/O / GA (TMJ AFCS 4.3.8.2)
        if (!hdgM && this.latEng === 0) { this.holdRoll(); }
        if (!vsM && !altM && !flc && !gsAct) { this.holdPitch(); }
        K('AUTOPILOT_ON'); this.fdWant = true; break;
      case 'YD':
        if (yd) { K('YAW_DAMPER_OFF'); if (ap) { K('AUTOPILOT_OFF'); } }
        else if (!this.onGround() && pwr && Math.abs(num('PLANE BANK DEGREES', 'degrees')) <= YD_ENG_BANK) { K('YAW_DAMPER_ON'); }   // v1.75: +-45 deg
        break;
      case 'HDG':
        // v0.69 (the author: 'HDG mode immediately captures on the ground in TO mode. I believe it should be wings level until 400 and then
        // capture heading or LNAV'): on the ground and after take-off below 400 ft RA (the LNAV inhibit, v0.53a) HDG arms (white HDG) and
        // T/O keeps the wings level; it engages at 400 ft RA.  Above that HDG engages at once and cancels the wings-level part of T/O / GA
        // (TMJ AFCS 4.3.8).  INFERRED for the ground phase (the author's choice; the TMJ does not inhibit HDG on the ground).
        if (this.lnInh && !hdgM) { if (this.latSrc) { this.cancelNav(false); } this.hdgArm = !this.hdgArm; this.fdWant = true; break; }
        this.hdgArm = false;
        if (this.latSrc) { this.cancelNav(false); this.hdgEngage(now); this.fdWant = true; break; }   // v0.25: HDG select resets NAV / APP
        if (hdgM) { this.hdgOff(); this.holdRoll(); } else { this.hdgEngage(now); this.fdWant = true; }
        break;
      case 'NAV':                                                          // v0.25
        this.hdgArm = false;
        if (this.latSrc === 'NAV') { this.cancelNav(true); break; }
        if (this.latSrc === 'APP' || this.latSrc === 'BC') { this.cancelNav(false); }   // v1.75: NAV cancels BC
        this.arm('NAV', now); break;
      case 'BC':                                                           // v1.75 (FCOM Autoflight 'Back Course Mode', TMJ AFCS 4.2.7)
        this.hdgArm = false;
        if (this.latSrc === 'BC') { this.cancelNav(true); break; }
        if (!pwr || num(NAVSRC(1)) > 0.5 || !navIsLoc()) { break; }        // V/L the coupled side's source, a localizer tuned (INFERRED: else no effect)
        if (this.latSrc) { this.cancelNav(false); }                        // NAV / APP (LOC armed over LNAV included)
        this.arm('BC', now); break;
      case 'APP':
        this.hdgArm = false;
        // v0.70 (KDAB ILS 7L 19:43, the author: 'very rough transition from magenta to green needles'): APP pushed while LNAV flies with the
        // FMS as source and a localizer on NAV 1 arms LOC / GS (white) and LNAV (and VNAV) fly on; at the LOC capture the nav source
        // goes to LOC 1 and the sim's approach hold takes over (locCapture).  Was: APP dropped LNAV at once into the sim's HDG hold
        // (pitch actuator reset) and VPTH reverted to VFLCH.  Pushed again: the arm is cleared, LNAV stays.  INFERRED (no FCOM text
        // on APP over LNAV; the TMJ's LOC capture drops the 'heading select' that flew the intercept the same way).
        if (this.latEng === 5 && num(NAVSRC(1)) > 0.5 && navIsLoc()) {
          this.locArm = this.locArm.on ? { on: false, t: 0, freq: 0 } : { on: true, t: now, freq: num('NAV ACTIVE FREQUENCY:1', 'MHz') };
          this.gs.arm = this.locArm.on && !this.appSim();                  // v0.90
          this.devPrev = NaN; this.closure = 0; this.fdWant = true; break;
        }
        if (this.latSrc === 'APP') { this.cancelNav(true); break; }
        if (this.latSrc === 'NAV' || this.latSrc === 'BC') { this.cancelNav(false); }   // v1.75: APP cancels BC
        this.arm('APP', now); break;
      case 'FLCH': {                                                       // v0.25: climb / descend to the preselect at the IAS bug
        if (flc || this.flcPend) {                                       // -> PIT (the update re-arms ASEL)
          this.flcPend = null; this.flcEng.t = -1e9; if (flcSim) { K('FLIGHT_LEVEL_CHANGE_OFF'); } if (rawAlt) { K('AP_ALT_HOLD_OFF'); }
          if (own) { this.fl.on = false; if (vsSim) { K('AP_VS_OFF'); } }   // v0.71
          this.holdPitch(); break;
        }
        const alt = num('INDICATED ALTITUDE:1', 'feet'), sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet');
        if (!pwr || num(AP_LV.ALT_SET) < 0.5 || Math.abs(sel - alt) < 100) { break; }   // nothing to fly to
        // v0.58: the IAS bug syncs to the present airspeed (TMJ AFCS ch. 22 IC-800 FLCH; the author's choice)
        const spd = this.wr('ias', now, Math.max(80, Math.min(320, Math.round(num('AIRSPEED INDICATED', 'knots'))))); setL(AP_LV.IAS_SET, 1);
        if (!this.flcSim()) { this.flcEng = { t: now, n: 0 }; this.flcEngage(spd, now); break; }   // v0.71: our law on the sim's VS mode (FLCH_LAW)
        if (vsSim) { K('AP_VS_OFF'); }
        if (rawAlt) { K('AP_ALT_HOLD_OFF'); }                             // ALT hold, or the lock the sim reads with an armed preselect
        this.flcEng = { t: now, n: 0 }; this.aselCapT = -1; this.capVsT = -1; this.fdWant = true;
        // v0.58: an ALTITUDE ARM left from VS would make the sim capture at once - clear it first, engage on the next update
        if (num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5) { apMode(AP_MODE.AltArm, false); this.flcPend = { t: now, spd }; }
        else { this.engageFlc(spd, now); }
        break;
      }
      case 'VS':
        if (flcSim) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
        this.fl.on = false;                                                // v0.71: from our FLCH: VS at the present V/S (the sim's VS mode stays)
        if (vsM) { K('AP_VS_OFF'); if (rawAlt) { K('AP_ALT_HOLD_OFF'); } this.holdPitch(); } else { this.vsHold(now); }
        break;
      case 'ALT':
        if (flcSim) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
        this.fl.on = false;                                                // v0.71
        if (vsSim) { K('AP_VS_OFF'); }                                     // v0.25c: the lock may already read on (armed) - VS must go
        if (altM) { K('AP_ALT_HOLD_OFF'); this.holdPitch(); this.aselCapT = -1; }
        else {
          SimVar.SetSimVarValue('AUTOPILOT ALTITUDE LOCK VAR:3', 'feet', Math.round(num('INDICATED ALTITUDE:1', 'feet') / 10) * 10);
          K('ALTITUDE_SLOT_INDEX_SET', 3); K('AP_ALT_HOLD_ON'); this.ownAltT = now; this.aselCapT = -1; this.fdWant = true;
        }
        break;
      case 'STBY':
        this.ga = 0; this.gaLat = false; this.hdgArm = false;               // v0.29: STBY cancels TO / GA (FCOM p38)
        this.cancelNav(false);
        if (flcSim) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
        if (rawAlt && !altM) { K('AP_ALT_HOLD_OFF'); }                    // v0.25c: armed lock under VS / FLC
        this.hdgOff(); this.fl.on = false;                                 // v0.71
        if (vsSim) { K('AP_VS_OFF'); }
        if (altM) { K('AP_ALT_HOLD_OFF'); }
        this.holdRoll(); this.holdPitch(); this.aselCapT = -1;
        if (!ap) { this.fdWant = false; }
        break;
      case 'BANK': {                                                       // v1.75: stored; flown in HDG only (update -> the sim's max bank index)
        setL(AP_LV.BANK_LO, num(AP_LV.BANK_LO) > 0.5 ? 0 : 1); break;
      }
      case 'PITCH_UP': case 'PITCH_DN': {
        const up = e === 'PITCH_UP';
        if (this.vnav) { if (Math.round(num(FMS.VN_MODE)) === 4) { this.vnavOff(false, VNAV_OFF.WHEEL); } else { break; } }   // VALT: wheel resets it; VFLCH / VPTH: no effect
        if (flc || gsAct) { break; }                                       // v0.25: no effect in FLCH / GS (FCOM p22, p34)
        if (this.ga) { this.ga = 0; }                                      // v0.29: TO / GA -> PIT from the 8 deg reference (INFERRED)
        if (altM) { K('AP_ALT_HOLD_OFF'); this.vsHold(now); break; }      // FCOM: wheel cancels ALT / ASEL CAP -> VS
        if (vsM && this.capVsT >= 0) { this.capVsT = -1; }                // v0.33c: ... also our VS-based capture (stays VS)
        if (vsM) { K(up ? 'AP_VS_VAR_INC' : 'AP_VS_VAR_DEC'); break; }
        K(up ? 'AP_PITCH_REF_INC_UP' : 'AP_PITCH_REF_INC_DN'); break;
      }
      case 'HDG_INC': case 'HDG_DEC': {
        const d = this.step('hdg', 1, 5, now) * (e === 'HDG_INC' ? 1 : -1);
        const v = this.wr('hdg', now, ((Math.round(this.rd('hdg', now, () => num('AUTOPILOT HEADING LOCK DIR:1', 'degrees'))) + d) % 360 + 360) % 360);
        K('HEADING_BUG_SET', v === 0 ? 360 : v, 1); break;
      }
      case 'HDG_SYNC': {
        const v = this.wr('hdg', now, Math.round(num('PLANE HEADING DEGREES MAGNETIC', 'degrees')) % 360); K('HEADING_BUG_SET', v === 0 ? 360 : v, 1); break;
      }
      case 'ALT_INC': case 'ALT_DEC': {
        if (!this.vnav && this.aselCapT >= 0 && altM) { this.aselCancel(now); }   // v0.29c / v0.85c: TMJ AFCS 4.3.4 NOTE
        const d = this.step('alt', 100, 500, now) * (e === 'ALT_INC' ? 1 : -1);
        const cur = this.rd('alt', now, () => num(AP_LV.ALT_SET) > 0.5 ? num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet') : Math.round(num('INDICATED ALTITUDE:1', 'feet') / 100) * 100);
        const v = this.wr('alt', now, Math.max(0, Math.min(ALT_SEL_MAX, Math.round((cur + d) / 100) * 100)));
        SimVar.SetSimVarValue('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet', v); setL(AP_LV.ALT_SET, 1); break;
      }
      case 'IAS_INC': case 'IAS_DEC': {
        const d = this.step('ias', 1, 5, now) * (e === 'IAS_INC' ? 1 : -1);
        const cur = this.rd('ias', now, () => num(AP_LV.IAS_SET) > 0.5 ? num('AUTOPILOT AIRSPEED HOLD VAR', 'knots') : Math.max(100, Math.round(num('AIRSPEED INDICATED', 'knots'))));
        SimVar.SetSimVarValue('K:AP_SPD_VAR_SET', 'number', this.wr('ias', now, Math.max(80, Math.min(320, Math.round(cur + d))))); setL(AP_LV.IAS_SET, 1); break;
      }
      case 'FMS_L': case 'FMS_R': {                                       // v0.27: nav source FMS <-> VOR / LOC
        const i = e === 'FMS_L' ? 1 : 2, v = NAVSRC(i);
        // v0.72: with the preview on, FMS removes it ('Push the FMS button ... to remove the preview course information', FCOM p. 32)
        if (num(v) > 0.5 && num(PREV.ON(i)) > 0.5) { setL(PREV.ON(i), 0); break; }
        const to = num(v) > 0.5 ? 0 : 1; setL(v, to); setL(PREV.ON(i), 0);
        if (i === 1 && (this.latSrc === 'NAV' || this.latSrc === 'BC')) { this.cancelNav(true); }   // the coupled side's source changed: NAV drops (FCOM); v1.75 BC too
        if (i === 1 && to === 0) { this.vnavOff(true, VNAV_OFF.SRC); }                  // VNAV needs the FMS as source (VN-3)
        break;
      }
      case 'VL_L': case 'VL_R': {
        // v0.72 V/L (FCOM p. 21: 'Selects on side VOR/LOC navigation ... When in FMS mode, allows selection of the preview mode'): with the
        // FMS as the source the first push previews the onside VOR / LOC (ghost needles, p. 32); pushed again VOR / LOC becomes the source
        // (INFERRED - the Primus DCP two-push).  With VOR / LOC already the source nothing changes (the off-side source is not modelled).
        const i = e === 'VL_L' ? 1 : 2, v = NAVSRC(i);
        if (num(v) < 0.5) { break; }
        if (num(PREV.ON(i)) < 0.5) { setL(PREV.ON(i), 1); break; }
        setL(PREV.ON(i), 0); setL(v, 0);
        if (i === 1 && (this.latSrc === 'NAV' || this.latSrc === 'BC')) { this.cancelNav(true); }
        if (i === 1) { this.vnavOff(true, VNAV_OFF.SRC); }
        break;
      }
      case 'BRG1_L': case 'BRG2_L': case 'BRG1_R': case 'BRG2_R': {      // v0.71: DCP bearing pointer selectors - VOR, ADF, FMS, OFF (FCOM p. 21)
        const v = BRG.SRC(e.charAt(3) === '2' ? 2 : 1, e.endsWith('_R') ? 2 : 1); setL(v, (Math.round(num(v)) + 1) % BRG.N); break;
      }
      case 'FMT_L': case 'FMT_R': {                                       // v0.24d: DCP FMT - PFD HSI rose -> arc -> arc + WX (FCOM p. 20)
        const v = `L:DO328_PFD_FMT_${e === 'FMT_L' ? 1 : 2}`; setL(v, (Math.round(num(v)) + 1) % 3); break;
      }
      default: {
        const m = /^(CRS|BARO|DH|BAROU|MDA)([12])_?(INC|DEC|DIR|STD|PRE|)$/.exec(e);
        if (!m) { return true; }                                         // NAV / APP / BC / FLCH / VNAV / CPL: not modelled yet
        const i = parseInt(m[2], 10), op = m[3];
        if (m[1] === 'CRS') {
          if (op === 'DIR') {
            if (num(`NAV HAS NAV:${i}`, 'bool') > 0.5) { K(`VOR${i}_SET`, Math.round((num(`NAV RADIAL:${i}`, 'degrees') + 180) % 360)); }
          } else {
            const d = this.step('crs' + i, 1, 5, now) * (op === 'INC' ? 1 : -1);
            K(`VOR${i}_SET`, this.wr('crs' + i, now, ((Math.round(this.rd('crs' + i, now, () => num(`NAV OBS:${i}`, 'degrees'))) + d) % 360 + 360) % 360));
          }
        } else if (m[1] === 'BARO') {
          const stdV = `L:DO328_BARO_STD_${i}`, prevV = `L:DO328_BARO_PREV_${i}`, std = num(stdV) > 0.5;
          const j = 3 - i, sync = this.syncOn();
          if (op === 'STD') {                                            // PUSH STD: STD <-> the previous setting
            if (std) {
              setL(stdV, 0); const pv = num(prevV);
              if (pv > 700) { K('KOHLSMAN_SET', Math.round(this.wr('baro' + i, now, pv) * 16), i); }
              if (sync) { setL(`L:DO328_BARO_STD_${j}`, 0); if (pv > 700) { setL(`L:DO328_BARO_PREV_${j}`, pv); K('KOHLSMAN_SET', Math.round(this.wr('baro' + j, now, pv) * 16), j); } }
            } else {
              const cur = this.rd('baro' + i, now, () => num(`KOHLSMAN SETTING MB:${i}`, 'millibars'));
              setL(prevV, cur); setL(stdV, 1); K('KOHLSMAN_SET', Math.round(this.wr('baro' + i, now, 1013.25) * 16), i);
              if (sync) { setL(`L:DO328_BARO_PREV_${j}`, cur); setL(`L:DO328_BARO_STD_${j}`, 1); K('KOHLSMAN_SET', Math.round(this.wr('baro' + j, now, 1013.25) * 16), j); }
            }
            break;
          }
          if (std) { setL(stdV, 0); }                                    // turning the knob leaves STD (from 1013 / 29.92)
          const hpa = num(`L:DO328_BARO_HPA_${i}`) > 0.5, mb = this.rd('baro' + i, now, () => num(`KOHLSMAN SETTING MB:${i}`, 'millibars')), sg = op === 'INC' ? 1 : -1;
          const nmb = hpa ? Math.round(mb) + sg : (Math.round(mb / 33.8639 * 100) + sg) / 100 * 33.8639;
          const v = this.wr('baro' + i, now, Math.max(745, Math.min(1100, nmb)));
          K('KOHLSMAN_SET', Math.round(v * 16), i);
          if (sync) { setL(`L:DO328_BARO_STD_${j}`, 0); K('KOHLSMAN_SET', Math.round(this.wr('baro' + j, now, v) * 16), j); }   // v0.68c
        } else if (m[1] === 'MDA') {
          setL(`L:DO328_MDA_${i}`, num(`L:DO328_MDA_${i}`) > 0.5 ? 0 : 1);
        } else if (m[1] === 'BAROU') {
          setL(`L:DO328_BARO_HPA_${i}`, num(`L:DO328_BARO_HPA_${i}`) > 0.5 ? 0 : 1);
        } else if (m[1] === 'DH') {
          // v0.68c: the value of the reference the ring selects (DH radio 0-2,500 ft, MDA baro 0-16,000 ft); PUSH PRE = 200 / 1,500 ft
          const mda = num(MINS.MDA(i)) > 0.5, vk = (mda ? 'mdav' : 'dhv') + i, lv = mda ? MINS.MDAV(i) : MINS.DHV(i);
          let v: number;
          if (op === 'PRE') { v = mda ? MINS.MDA_PRE : MINS.DH_PRE; }
          else {
            const s = this.step('dh' + i, 10, 100, now), burst = (this.knobT['dh' + i] || []).length >= 6;
            const d = (mda && burst ? 500 : s) * (op === 'INC' ? 1 : -1);   // MDA: 500 ft detents when spun hard (INFERRED, 16,000 ft range)
            v = Math.max(0, Math.min(mda ? MINS.MDA_MAX : MINS.DH_MAX, Math.round(this.rd(vk, now, () => num(lv)) / 10) * 10 + d));
          }
          this.setMins(i, mda, v, now);
          if (this.syncOn()) { this.setMins(3 - i, mda, v, now); }
        }
      }
    }
    return true;
  }

  /** v0.27 LNAV engaged: FMS roll command -> the sim's bank hold reference (3 deg/s, BANK limit); invalid 3 s -> ROL */
  private steerLnav(now: number): void {
    if (num(FMS.VALID) > 0.5) { this.lnValidT = now; }
    if (now - this.lnValidT > 3000 || num(NAVSRC(1)) < 0.5) { this.cancelNav(true); return; }
    const lim = num(FMS.MAX_BANK) || 25;                                      // v1.75: BANK (17 deg) is HDG select only (FCOM / TMJ AFCS)
    this.bankTo(now, num(FMS.BANK), lim, num(FMS.ROLL_RATE) || 3);          // build 3: 5.5 deg/s in FMS approach, 30 deg in holds
  }
  /** the sim's bank hold flies `want` (deg, + = left as PLANE BANK DEGREES): rate limited at rr deg/s, at most lim; lnBank is the
   *  commanded bank (LNAV / HDG).  refCap: the most the (lead) reference may ask for (LNAV lim + 3) */
  private bankTo(now: number, want: number, lim: number, rr: number, refCap = lim + 3): void {
    const dt = Math.min(0.5, Math.max(0, (now - this.lnT) / 1000)); this.lnT = now;
    const w = Math.max(-lim, Math.min(lim, want)), prev = this.lnBank;
    this.lnBank += Math.max(-rr * dt, Math.min(rr * dt, w - this.lnBank));
    // v0.35: the sim's bank hold lags its reference (~3 s, see shared/BankLead.ts) - lead it so the aircraft flies the rate-limited bank
    const ref = bankLead(this.lnBank, prev, dt, num('PLANE BANK DEGREES', 'degrees'), lim,
      leadParam(num('L:DO328_AP_BANK_FF'), BANK_LEAD.TFF), leadParam(num('L:DO328_AP_BANK_K'), BANK_LEAD.K));
    SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', Math.round(Math.max(-refCap, Math.min(refCap, ref)) * 10) / 10);
    if (num('AUTOPILOT BANK HOLD', 'bool') < 0.5 && now - (this.last['_bhT'] || 0) > 1000) { this.last['_bhT'] = now; apMode(AP_MODE.Bank, true); }
  }
  /** v0.70 HDG select (HDG_LAW): the heading bug flown on the sim's bank hold */
  private steerHdg(now: number): void {
    const lim = num(AP_LV.BANK_LO) > 0.5 ? HDG_LAW.LIM_LO : HDG_LAW.LIM;
    let e = w180(num('AUTOPILOT HEADING LOCK DIR:1', 'degrees') - num('PLANE HEADING DEGREES MAGNETIC', 'degrees'));   // + = right of us
    const dir = -Math.sign(this.lnBank);                                    // the turn in progress: +1 right (bank + = left)
    if (Math.abs(e) > 160 && Math.abs(this.lnBank) > 5 && Math.sign(e) !== dir) { e += 360 * dir; }   // bug moved across 180: keep turning
    const rate = Math.max(-HDG_LAW.RATE, Math.min(HDG_LAW.RATE, e / HDG_LAW.TAU));
    const tas = Math.max(100, num('AIRSPEED TRUE', 'knots')) * 0.514444;
    this.bankTo(now, -Math.atan(rate * Math.PI / 180 * tas / 9.80665) * 180 / Math.PI, lim, HDG_LAW.ROLL, lim);   // FCOM limit: the reference too
  }
  /** v0.90 LOC (IlsLaw.locBank) on the sim's bank hold; the localizer lost for LOST_MS -> the approach is cancelled (ROL).
   *  v1.75: BC (latEng 8) the same law on the back course inputs; 25 deg whatever the BANK setting (HDG only) */
  private steerLoc(now: number): void {
    if (num('NAV HAS NAV:1', 'bool') > 0.5 && num('NAV HAS LOCALIZER:1', 'bool') > 0.5) { this.locLostT = -1; }
    else if (this.locLostT < 0) { this.locLostT = now; }
    else if (now - this.locLostT > LOCL.LOST_MS) { this.cancelNav(true); return; }
    const x = this.latEng === 8 ? bcInputs() : locInputs(), lim = LOCL.LIM;
    this.set(ILS_LV.LOC_XTK, Math.round(x.xtkFt));
    this.bankTo(now, locBank(x, lim), lim, LOCL.ROLL, lim);
  }
  /** v0.90 GS captured: our law on the sim's VS mode, starting at the present V/S.  VNAV / FLCH / TO-GA end (FCOM: GS capture cancels
   *  the other vertical modes); the sim's FLC / ALT hold and its altitude arm go (the preselect - usually the missed approach altitude -
   *  must not be captured on the way down).
   *  v1.23c (the author, KMYR ILS 36 2026-10-25: 'glideslope "captured" but never tracked. Even with hand flying the flight directors seemed
   *  confused'; recording ftrec_ils.json t 7270-7310): the GS captured 50 ft ABOVE the 2,000 ft preselect (flap / gear balloon in VS 0);
   *  0.8 s later, as the law's V/S turned towards the preselect, the sim's VS mode captured it by itself (ALTITUDE ARM read 0) - ALT hold
   *  on slot 3 at 2,000 for 31 s while the FMA read GS; every re-engagement of VS (gsFly, 600 ms) was captured again at once; the sim's
   *  flight director followed its ALT hold (pitch to 2,050 ft) until the AP went off and the aircraft sank below the preselect.  Under our
   *  GS the sim's VS mode now watches altitude slot 2 parked at GS_PARK_FT (never reached on an approach); the preselect stays in slot 1
   *  (ALT knob, PFDs) and the slot goes back to 1 when the GS ends (update). */
  private gsSlot(now: number, force = false): void {
    const slot = Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number'));
    if (!force && slot === GS_SLOT && Math.abs(num(`AUTOPILOT ALTITUDE LOCK VAR:${GS_SLOT}`, 'feet') - GS_PARK_FT) < 1) { return; }
    if (!force && now - (this.last['_gsSlotT'] ?? -1e9) < 500) { return; }
    this.last['_gsSlotT'] = now;
    SimVar.SetSimVarValue(`AUTOPILOT ALTITUDE LOCK VAR:${GS_SLOT}`, 'feet', GS_PARK_FT); K('ALTITUDE_SLOT_INDEX_SET', GS_SLOT);
  }
  private gsEngage(now: number): void {
    this.gs = { arm: false, on: true, lostT: -1 }; this.gsl.t = -1;
    if (this.vnav) { this.vnavOff(false, VNAV_OFF.GS); }
    this.fl.on = false; this.flcPend = null; this.aselCapT = -1; this.capVsT = -1; this.fdWant = true;
    const v = vsStep(this.gsl.step(now, gsInputs()));
    const vsSim = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5;
    if (num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5) { K('FLIGHT_LEVEL_CHANGE_OFF'); }
    if (num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5 && !vsSim) { K('AP_ALT_HOLD_OFF'); }
    if (num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5) { apMode(AP_MODE.AltArm, false); }
    this.gsSlot(now, true);                                                // v1.23c: before the V/S reference turns towards the preselect
    if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); }
    K('AP_VS_VAR_SET_ENGLISH', v);
    if (!vsSim) { K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', v); }
    this.last['_gsVsT'] = now; this.last['_gsEngT'] = now;
  }
  /** v0.90 GS engaged: the law's V/S to the sim's VS mode (re-engaged if the sim dropped it); the glideslope lost for LOST_MS -> PIT */
  private gsFly(now: number): void {
    if (num('NAV HAS GLIDE SLOPE:1', 'bool') > 0.5) { this.gs.lostT = -1; }
    else if (this.gs.lostT < 0) { this.gs.lostT = now; }
    else if (now - this.gs.lostT > GSL.LOST_MS) { this.gs = { arm: false, on: false, lostT: -1 }; this.holdPitch(); return; }
    if (this.tcsOn) { this.gsl.t = -1; }                                     // TCS held: restarts at the V/S at the release
    const raw = this.gsl.step(now, gsInputs()), v = vsStep(raw);
    this.set(ILS_LV.GS_CMD, Math.round(raw)); this.set(ILS_LV.GS_HDEV, Math.round(this.gsl.hdev));
    if (num('AUTOPILOT VERTICAL HOLD', 'bool') < 0.5) {
      if (now - (this.last['_gsEngT'] ?? -1e9) > 600) {                    // the sim dropped its VS mode: engage it again
        this.last['_gsEngT'] = now;
        if (num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5) { K('AP_ALT_HOLD_OFF'); }
        this.gsSlot(now, true);                                            // v1.23c: slot 2 (parked), not the preselect's slot 1
        if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); }
        K('AP_VS_VAR_SET_ENGLISH', v); K('AP_VS_ON'); K('AP_VS_VAR_SET_ENGLISH', v);
      }
      return;
    }
    this.gsSlot(now);                                                      // v1.23c: kept on slot 2 while the GS is ours
    if (Math.abs(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute') - v) >= 50 && now - (this.last['_gsVsT'] ?? -1e9) > 250) {
      this.last['_gsVsT'] = now; if (CO.ap) { Coherent.call('AP_VS_VAR_SET_ENGLISH', 1, v); } K('AP_VS_VAR_SET_ENGLISH', v);
    }
  }
  /** v0.70: HDG select on (our law; from LNAV the commanded bank carries on, otherwise it starts at the present bank) */
  private hdgEngage(now: number): void {
    if (num('AUTOPILOT HEADING LOCK', 'bool') > 0.5) { K('AP_HDG_HOLD_OFF'); }
    if (this.hdgOn) { return; }
    this.hdgOn = true; this.gaLat = false;
    if (this.latEng !== 5) { this.lnBank = num('PLANE BANK DEGREES', 'degrees'); }
    this.lnT = now; SimVar.SetSimVarValue('AUTOPILOT BANK HOLD REF', 'degrees', Math.round(this.lnBank * 10) / 10); apMode(AP_MODE.Bank, true);
  }
  private hdgOff(): void {
    this.hdgOn = false;
    if (num('AUTOPILOT HEADING LOCK', 'bool') > 0.5) { K('AP_HDG_HOLD_OFF'); }
  }

  public update(now: number): void {
    listeners();
    if (!this.init) {                                                    // preselect watched in slot 1 from the start
      this.init = true; K('ALTITUDE_SLOT_INDEX_SET', 1); setL(VNAV_LV.ON, 0);
    }
    this.poll(now);
    this.minsTick(now);                                                    // v0.68c
    if (this.togaReq) { this.togaReq = false; this.toga(now); }          // v0.29
    this.tcs(now);                                                         // v0.36
    const ap = num('AUTOPILOT MASTER', 'bool') > 0.5, yd = num('AUTOPILOT YAW DAMPER', 'bool') > 0.5;
    // v0.47 Failures app: the coupled side's (pilot's) AHRS or MADC failed - through the reversion selection - disengages the
    // autopilot (TMJ AFCS 4.3.8.3); the disconnect is the normal one (red AP flash)
    if (ap && !this.sensorsValid() && now - (this.last['_sensOffT'] || 0) > 1000) { this.last['_sensOffT'] = now; K('AUTOPILOT_OFF'); }
    // v0.70: HDG is our law on the sim's bank hold (HDG_LAW); the sim's HDG hold engaged from outside (a key binding) becomes ours
    if (num('AUTOPILOT HEADING LOCK', 'bool') > 0.5 && now - (this.last['_simHdgT'] ?? -1e9) > 1000) {
      this.last['_simHdgT'] = now;
      if (this.pwr() && !this.onGround()) { if (this.latSrc) { this.cancelNav(false); } this.hdgEngage(now); } else { this.hdgOff(); }
    }
    const hdgM = this.hdgOn, vsSim = num('AUTOPILOT VERTICAL HOLD', 'bool') > 0.5;
    const fd = num('AUTOPILOT FLIGHT DIRECTOR ACTIVE:1', 'bool') > 0.5;
    const navLock = num('AUTOPILOT NAV1 LOCK', 'bool') > 0.5, aprHold = num('AUTOPILOT APPROACH HOLD', 'bool') > 0.5;
    const flcSim = num('AUTOPILOT FLIGHT LEVEL CHANGE', 'bool') > 0.5;
    const gsArm = num('AUTOPILOT GLIDESLOPE ARM', 'bool') > 0.5, gsAct = this.gsActive();   // v0.90: ours included
    let altM = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5 && !vsSim && !flcSim && !gsAct;     // v0.25c: hold only (see onH)
    // v0.71 our FLCH (FLCH_LAW on the sim's VS mode): ends when the sim's VS mode goes (its capture of the preselect -> ASEL / ALT, or
    // dropped), with VNAV, a GS capture or FGC power; while TCS is held the law follows the aircraft (restarts at the release)
    if (this.fl.on && (this.vnav || gsAct || !this.pwr() || (!vsSim && now - this.fl.engT > 1500))) { this.fl.on = false; }
    if (this.fl.on) { if (this.tcsOn) { this.fll.t = -1; } this.flcFly(now); }
    const own = this.fl.on, vsM = vsSim && !own && !this.gs.on, flc = flcSim || own;     // the FGC modes (FMA, lights, buttons); v0.90: our GS on the sim's VS mode
    const rawAltNow = num('AUTOPILOT ALTITUDE LOCK', 'bool') > 0.5;                       // v0.65: GA grace (the sim's lock, whatever mode)
    // v0.33c (flight test 2026-10-09: 'it went to GA ASEL on the ground and then lining up for take off the FDs were commanding a nose
    // down attitude'): with ASEL armed on the ground the sim captured at once - ALT hold at field elevation, which ended T/O (the lateral
    // side then read GA) and pulled the bars down.  On the ground: no capture arming (below) and a sim ALT hold we did not ask for is
    // switched off again; it neither ends T/O nor starts an ASEL capture.
    const gnd = this.onGround();
    if (gnd && altM && now - this.ownAltT > 1500) {
      if (now - (this.last['_gAltOffT'] || 0) > 1000) { this.last['_gAltOffT'] = now; K('AP_ALT_HOLD_OFF'); if (num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5) { apMode(AP_MODE.AltArm, false); } }
      altM = false;
    }
    // v0.58: FLCH engage waiting for the sim's altitude arm to clear (at most 1 s); FLC dropped into ALT by the sim far from the preselect
    // within 4 s of the push -> arm cleared, FLC engaged again (twice at most)
    if (this.flcPend && (num('AUTOPILOT ALTITUDE ARM', 'bool') < 0.5 || now - this.flcPend.t > 1000)) {
      const sp = this.flcPend.spd; this.flcPend = null;
      if (this.flcSim()) { this.engageFlc(sp, now); } else { this.flcEngage(sp, now, true); }   // v0.71b: our law too
    }
    if (!this.vnav && !flcSim && altM && !this.flcPend && now - this.flcEng.t < 4000 && this.flcEng.n < 2 && now - this.ownAltT > 1500) {
      const vsNow = num('VERTICAL SPEED', 'feet per minute'), selNow = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet');
      if (Math.abs(selNow - num('INDICATED ALTITUDE:1', 'feet')) > flcLead(vsNow) + 200) {
        this.flcEng.n++; K('AP_ALT_HOLD_OFF'); apMode(AP_MODE.AltArm, false); this.flcPend = { t: now, spd: this.flcSpd.v }; altM = false;
        this.set('L:DO328_FLC_REENG_N', num('L:DO328_FLC_REENG_N') + 1);
      }
    }
    // v0.85c: a preselect change during the ASEL capture by any path (our knob is handled in onH; a hardware binding writes the sim's
    // slot 1 directly) cancels the capture; for 3 s after a cancel a re-capture by the sim is undone (FMA PIT meanwhile).  In a settled
    // ALT hold the sim's altitude arm has no job - left on, a preselect change can be copied into the held slot - so it goes off.
    { const selNow = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), selPrev = this.last['_selV'];
      this.last['_selV'] = selNow;
      if (!this.vnav && !gnd && altM && this.aselCapT >= 0 && selPrev !== undefined && Math.abs(selNow - selPrev) >= 50) { this.aselCancel(now); altM = false; }
      if (this.aselCxlT >= 0) {
        // ends after 3 s or with any vertical mode the pilot / the normal capture engages (VS, FLCH, our ALT button, VNAV, the
        // capture hand-over to the sim's VS inside the lead)
        if (this.vnav || vsSim || flcSim || this.fl.on || this.capVsT >= 0 || this.ownAltT > this.aselCxlT || now - this.aselCxlT > 3000) { this.aselCxlT = -1; }
        else if (altM) {
          if (now - (this.last['_cxlT'] || 0) > 300) { this.last['_cxlT'] = now; apMode(AP_MODE.AltArm, false); K('AP_ALT_HOLD_OFF'); this.holdPitch(); }
          altM = false; this.aselCapT = -1;
        }
      }
      if (!this.vnav && !gnd && altM && this.aselCapT < 0 && !this.flcPend && num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5 &&
          now - (this.last['_altDisarmT'] || 0) > 2000) { this.last['_altDisarmT'] = now; apMode(AP_MODE.AltArm, false); }
    }
    // v0.72: the preview exists only with the FMS as the side's source (a change to VOR / LOC by any path ends it)
    for (const k of [1, 2]) { if (num(NAVSRC(k)) < 0.5 && num(PREV.ON(k)) > 0.5) { setL(PREV.ON(k), 0); } }
    // FMS build 3: VNAV - cancels (power, GS capture, source, FMS VNAV unavailable 3 s) and the submode on the sim autopilot
    let vnReq = 0, simCap = false;
    if (this.vnav) {
      if (!this.pwr() || gsAct || num(NAVSRC(1)) < 0.5) { this.vnavOff(!gsAct, !this.pwr() ? VNAV_OFF.PWR : gsAct ? VNAV_OFF.GS : VNAV_OFF.SRC); }
      else if (num(FMS.VN_AVAIL) < 0.5) { if (this.vnBad < 0) { this.vnBad = now; } else if (now - this.vnBad > 3000) { this.vnavOff(true, VNAV_OFF.UNAVAIL); } }
      else { this.vnBad = -1; }
    }
    if (this.vnav) {
      vnReq = Math.round(num(FMS.VN_MODE));
      const selA = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), h = num('INDICATED ALTITUDE:1', 'feet');
      simCap = altM && (vnReq === 2 || vnReq === 3 || vnReq === 5) && Math.abs(h - selA) < Math.max(300, flcLead(num('VERTICAL SPEED', 'feet per minute')) + 150);   // the sim captured the preselector itself (v0.58: within the FLC lead)
      const guarding = this.selGuard(now, gnd);                           // v0.69
      if (!simCap && !guarding) { this.execVnav(now, vnReq); }
      this.set('L:DO328_VNAV_SIMCAP', simCap ? 1 : 0);
      this.fdWant = true;
    }
    { const hs = num(FMS.HDGSEL_N); if (this.hdgSelN >= 0 && hs !== this.hdgSelN && this.latEng === 5) { this.cancelNav(false); this.hdgEngage(now); } this.hdgSelN = hs; }
    // AP disconnect: flashing red AP on both PFDs until AP DISC is pushed again at least 1 s after the disengage (v0.33 yoke pass,
    // YokeLogic -> apDiscPressed; Autoflight 'AP Disconnect Button', NOTE 3) or the AP is engaged again (was a 5 s timer)
    const tcsHold = this.tcsOn && this.tcsAp;                             // v0.36: servos released by TCS - no disconnect, 'TCS' on the PFD
    if (this.apWas && !ap && !tcsHold) { this.discT = now; }
    this.apWas = ap;
    if (ap) { this.discT = -1; }
    const disc = this.discT >= 0;
    this.set(AP_LV.AP, ap ? 1 : tcsHold ? 3 : disc ? 2 : 0);
    // flight director: on with the AP or any selected mode, off after STBY with the AP off
    if (ap || hdgM || vsM || altM || navLock || aprHold || flc || this.latSrc || this.ga) { this.fdWant = true; }
    if (fd !== this.fdWant && now - this.fdT > 1500) { this.fdT = now; K('TOGGLE_FLIGHT_DIRECTOR', 1); }
    const guide = ap || fd;
    this.set(AP_LV.FD, guide && fd ? 1 : 0);
    // ---- lateral (v0.25: NAV / APP armed -> captured by our detector -> the sim's NAV 1 / approach hold)
    if (gnd) { this.lnInh = true; } else if (this.lnInh && num('RADIO HEIGHT', 'feet') > LNAV_MIN_RA) { this.lnInh = false; }   // v0.53a
    if (this.hdgArm && (!this.lnInh || !this.pwr())) {                     // v0.69: armed HDG engages at 400 ft RA after take-off
      const go = this.pwr(); this.hdgArm = false; if (go) { this.hdgEngage(now); this.fdWant = true; }
    }
    if (gnd && this.latEng === 5) {                                     // v0.53a: no LNAV steering on the ground - back to armed
      this.latEng = 0; this.lnBank = 0; this.wasActive = false; this.flashT = -1; this.devPrev = NaN; this.closure = 0;
      if (!this.gaLat && !this.hdgOn) { this.holdRoll(); }
    }
    const lnav = this.latArm === 5;
    if (this.latSrc && !lnav && Math.abs(num('NAV ACTIVE FREQUENCY:1', 'MHz') - this.navFreq) > 0.001) { this.cancelNav(true); }   // retuned
    if (this.latSrc && this.latEng === 0 && (lnav ? this.lnavDue(now) && !this.lnInh : this.captureDue(now) && now - this.engT >= 3000)) { this.capture(now); }   // v0.29c: armed + 3 s; v0.53a: LNAV not below 400 ft after T/O
    if (this.latEng && this.latEng !== 5 && !this.locOwn && now - this.engT > 2500 && !navLock && !aprHold) { this.cancelNav(true); }   // the sim dropped the mode
    if (this.latEng === 5) { this.steerLnav(now); }
    if (this.locArm.on && (this.latEng !== 5 || Math.abs(num('NAV ACTIVE FREQUENCY:1', 'MHz') - this.locArm.freq) > 0.001 || !navIsLoc())) { this.locArm.on = false; }
    if (this.locArm.on && now - this.locArm.t >= 3000 && this.captureDue(now)) { this.locCapture(now); }   // v0.70
    if (this.locOwn && (this.latEng === 4 || this.latEng === 8)) { this.steerLoc(now); }   // v0.90: our LOC law; v1.75 + BC
    if (!this.locArm.on && this.latSrc !== 'APP') { this.gs.arm = false; }   // v0.90: GS only with APP (or APP over LNAV)
    if (this.gs.arm && !this.gs.on && this.locOwn && this.latEng === 4 && !gnd && this.pwr() && num('NAV HAS GLIDE SLOPE:1', 'bool') > 0.5 &&
        now - this.engT > 1000 && gsCaptureDue(gsInputs())) { this.gsEngage(now); }
    if (this.gs.on) { this.gsFly(now); }
    else if (Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number')) === GS_SLOT && now - (this.last['_gsSlotT'] ?? -1e9) > 500) {
      this.last['_gsSlotT'] = now; K('ALTITUDE_SLOT_INDEX_SET', 1);       // v1.23c: the GS ended (GA, VS, ALT, cancel, lost) - slot 2 is only ours
    }
    if (this.hdgOn && !this.pwr()) { this.hdgOff(); }                       // FGC unpowered
    if (this.hdgOn) { this.steerHdg(now); }                                // v0.70
    // v1.75: the sim's max bank index (systems.cfg max_bank 27,17) - the low limit only while HDG select flies with BANK set
    { const mb = this.hdgOn && num(AP_LV.BANK_LO) > 0.5 ? 1 : 0; if (mb !== this.maxBankIdx) { this.maxBankIdx = mb; K('AP_MAX_BANK_SET', mb); } }
    const radio = this.latEng > 0 && (this.latEng === 5 || navLock || aprHold || this.locOwn) && !this.hdgOn;
    if (radio && !this.wasActive) { this.flashT = now; }
    this.wasActive = this.wasActive || radio;
    if (flcSim && this.flcSpd.n < 2 && now - this.flcSpd.t > 400 + 600 * this.flcSpd.n) { this.flcSpd.n++; K('AP_SPD_VAR_SET', this.flcSpd.v); }   // the sim may sync FLC to the present IAS
    // v0.29 TO / GA: another pitch mode ends it (VS / ALT / FLCH / GS / ASEL capture); HDG or a captured radio / LNAV mode takes the
    // lateral axis; the references are re-asserted (the sim re-syncs its pitch / bank hold references when modes change)
    // v0.65 (the author, route test 2026-10-13: 'GA mode fail didn't command the 8 degrees nose up it just stayed level'): GA pushed in VALT
    // - the sim still reported its ALT hold on the next tick (the AP_ALT_HOLD_OFF from toga() not yet applied), which read as 'another
    // pitch mode' and ended the vertical GA at once (FMA GA / ALT -> PIT, the FD held the level attitude; recording 9271.9 s).  For
    // GA_GRACE ms after the push the modes toga() switched off are switched off again instead (every 300 ms while they linger).
    // Only modes that were on at the push count as lingering; once read off, a mode coming on again is a new one (VS pressed, ASEL).
    const lg = this.gaLinger;
    if (!rawAltNow) { lg.alt = false; } if (!vsSim) { lg.vs = false; } if (!flcSim) { lg.flc = false; } if (!gsAct && !aprHold) { lg.gs = false; }
    const lingering = this.ga && now - this.gaEngT < GA_GRACE && ((lg.alt && rawAltNow) || (lg.vs && vsSim) || (lg.flc && flcSim) || (lg.gs && (gsAct || aprHold)));
    if (lingering && now - (this.last['_gaOffT'] || 0) > 300) {
      this.last['_gaOffT'] = now;
      if (lg.flc && flcSim) { K('FLIGHT_LEVEL_CHANGE_OFF'); } if (lg.alt && rawAltNow) { K('AP_ALT_HOLD_OFF'); } if (lg.vs && vsSim) { K('AP_VS_OFF'); }
      if (lg.gs && aprHold) { K('AP_APR_HOLD_OFF'); }                    // v0.71
    }
    const newVs = vsM && !(lingering && lg.vs), newAlt = altM && !(lingering && lg.alt), newFlc = own || (flcSim && !(lingering && lg.flc));
    const newGs = gsAct && !(this.ga && now - this.gaEngT < GA_GRACE && lg.gs);   // v0.71: the coupled ILS's GS still reported after the push
    if (this.ga && (newVs || newAlt || newFlc || newGs || (ap && now - this.gaEngT > 2000))) { this.ga = 0; }
    if (this.gaLat && ap && now - this.gaEngT > 2000) { this.gaLat = false; }           // v0.29c: the AP resets both portions
    if ((this.ga || this.gaLat) && !this.gaValid()) { this.ga = 0; this.gaLat = false; }   // TMJ AFCS 4.3.8.3   // v0.29b: + AP engaged (any way), invalid sensors
    if (this.gaLat && (this.hdgOn || radio)) { this.gaLat = false; }        // v0.29c: a vertical mode leaves the wings-level GA (TMJ AFCS 4.3)
    if (this.ga) { this.gaRamp(now); }
    if ((this.ga || this.gaLat) && now - this.gaT > 1000) {
      this.gaT = now;
      const pOff = this.ga && Math.abs(num('AUTOPILOT PITCH HOLD REF', 'degrees') + this.gaCmd) > 0.2;
      const bOff = this.gaLat && Math.abs(num('AUTOPILOT BANK HOLD REF', 'degrees')) > 0.2;
      if (pOff || bOff || (this.ga && num('AUTOPILOT PITCH HOLD', 'bool') < 0.5) || (this.gaLat && num('AUTOPILOT BANK HOLD', 'bool') < 0.5)) { this.gaRefs(); }
    }
    const lat = radio ? this.latEng : this.hdgOn ? 2 : this.gaLat ? (this.gaKind === 1 ? 6 : 7) : guide ? 1 : 0;
    this.set(AP_LV.LAT, lat); this.set(AP_LV.LAT_ARM, this.locArm.on ? 4 : this.latArm && !radio ? this.latArm : this.hdgArm ? 2 : 0);   // v0.69: 2 = HDG armed (white); v0.70 LOC over LNAV
    this.set(AP_LV.LAT_FL, this.flashT >= 0 && now - this.flashT < 5000 ? 1 : 0);
    // ---- vertical: the sim captured the preselect (ALT hold came on without our ALT button) -> ASEL until settled
    const alt = num('INDICATED ALTITUDE:1', 'feet'), vs = num('VERTICAL SPEED', 'feet per minute');
    if (altM && this.last['_altM'] === 0 && now - this.ownAltT > 1500) { this.aselCapT = now; this.settleT = -1; }
    this.last['_altM'] = altM ? 1 : 0;
    if (this.aselCapT >= 0) {
      // v0.58: the target of the slot the sim holds (a capture from FLC / VS holds slot 1; our ALT button uses slot 3)
      const slot = Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number'));
      const tgt = num(`AUTOPILOT ALTITUDE LOCK VAR:${slot === 1 || slot === 2 ? slot : 3}`, 'feet');
      if (!altM || now - this.aselCapT > 60000) { this.aselCapT = -1; }
      else if (Math.abs(alt - tgt) < 25 && Math.abs(vs) < 300) { this.aselCapT = -1; }   // v0.29c: TMJ AFCS 4.3.4 (25 ft, 5 ft/s)
      else { this.settleT = -1; }
    }
    if (this.capVsT >= 0 && ((!vsSim && now - this.capVsT > 1500) || now - this.capVsT > 90000)) { this.capVsT = -1; }   // (the sim takes a frame or two to report VS)
    let vert = gsAct || this.gs.on ? 6 : this.flcPend ? 5 : altM ? (this.aselCapT >= 0 ? 4 : 3) : flc ? 5 : vsM ? (this.capVsT >= 0 ? 4 : 2) : this.ga ? (this.ga === 1 ? 7 : 8) : guide ? 1 : 0;
    if (this.vnav && vnReq >= 2) { vert = simCap ? 11 : 7 + vnReq; }                // 9 VFLCH, 10 VASL, 11 VALT, 12 VPTH
    // v0.71 (KDAB RNAV 34 2026-10-16 19:37:48: VALT shown at 695 ft while the sim was still capturing the 500 ft selector at -670 fpm):
    // VALT only once the target is reached (25 ft, TMJ AFCS 4.3.4 as ASEL -> ALT); until then VASL.  Latched per VALT engagement.
    if (vert === 11) {
      const tg = simCap ? num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet') : num(FMS.VN_TGT);
      if (!this.valtSet && Math.abs(alt - tg) <= 25) { this.valtSet = true; }
      if (!this.valtSet) { vert = 10; }
    } else { this.valtSet = false; }
    this.set(AP_LV.VERT, vert);
    // ASEL armed: preselect set and ahead of the aircraft in PIT / VS / FLCH / TO / GA; keep the sim's altitude arm on so it captures slot 1
    const sel = num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet'), selSet = num(AP_LV.ALT_SET) > 0.5;
    const armed = guide && (vert === 1 || vert === 2 || vert === 5 || vert === 7 || vert === 8) && selSet && Math.abs(sel - alt) > 60 && (Math.sign(sel - alt) === Math.sign(vs) || Math.abs(vs) < 100);
    const gsArmed = (aprHold && gsArm && !gsAct) || (this.latSrc === 'APP' && this.latArm === 4 && this.latEng === 0) || this.locArm.on ||
      (this.gs.arm && !this.gs.on);   // v0.29c: armed with LOC (Fig. 33); v0.90 ours
    this.set(AP_LV.VERT_ARM, (armed ? 1 : 0) + (gsArmed ? 2 : 0) + (this.vnav ? (Math.round(num(FMS.VN_ARM)) & 28) : 0));
    // v0.33c: the sim's own capture is armed in VS / FLCH only (there it copies the preselect into the hold slot when it captures).  In
    // pitch hold (PIT / T/O / GA) the sim locked at once onto the stale hold slot (flight test 2026-10-09: ALT hold at field elevation on
    // the ground, bars nose down, T/O lost).  So in those modes ASEL stays our white arm until the aircraft is within the capture lead
    // (|V/S| x 0.15 min, at least 150 ft): then the sim gets VS at the present V/S with its capture armed and captures from there - the
    // FMA shows ASEL green from that moment (TMJ AFCS: ASEL capture ends T/O / GA).  Never on the ground.
    const pitchMode = vert === 1 || vert === 7 || vert === 8;
    // v0.58: in FLCH the sim captures the moment it is armed (FLC -> ALT hold) - armed only inside the capture lead
    // v0.71b: our FLCH too (the sim's VS mode captured at once when armed far) - also when it began this update (LOC capture from VFLCH)
    const flcFar = (vert === 5 || this.fl.on) && Math.abs(sel - alt) >= flcLead(vs);
    if (armed && !gnd && !pitchMode && !flcFar && !this.flcPend && num('AUTOPILOT ALTITUDE ARM', 'bool') < 0.5 && now - (this.last['_armT'] || 0) > 2000) {
      this.last['_armT'] = now; K('ALTITUDE_SLOT_INDEX_SET', 1); apMode(AP_MODE.AltArm, true);
    }
    if ((pitchMode || flcFar || this.gs.on) && !gnd && num('AUTOPILOT ALTITUDE ARM', 'bool') > 0.5 && now - (this.last['_disarmT'] || 0) > 2000) {   // v0.90: + our GS (the sim's VS mode)
      this.last['_disarmT'] = now; apMode(AP_MODE.AltArm, false);         // an arm left from another mode
    }
    if (armed && !gnd && pitchMode && Math.abs(sel - alt) < Math.max(150, Math.abs(vs) * 0.15) && now - (this.last['_capT'] || 0) > 3000) {
      this.last['_capT'] = now; this.vsHold(now); apMode(AP_MODE.AltArm, true); this.capVsT = now;
    }
    // ---- FGP button lights (mode bars) and AP / YD arrows
    const p = this.pwr() ? 1 : 0;
    if (!p) { this.ga = 0; this.gaLat = false; this.vnavOff(false, VNAV_OFF.PWR); }     // v0.29: FGC unpowered
    const vn = this.vnav;
    this.set(AP_LV.LT + 'HDG', p && this.hdgOn ? 1 : 0); this.set(AP_LV.LT + 'VS', p && vsM && !vn && !this.gs.on ? 1 : 0); this.set(AP_LV.LT + 'ALT', p && altM && !vn ? 1 : 0);
    this.set(AP_LV.LT + 'VNAV', p && vn ? 1 : 0);
    this.set(AP_LV.LT + 'BANK', p && num(AP_LV.BANK_LO) > 0.5 ? 1 : 0);
    this.set(AP_LV.LT + 'AP', p && ap ? 1 : 0); this.set(AP_LV.LT + 'YD', p && yd ? 1 : 0); this.set(AP_LV.LT + 'CPL', p);
    this.set(AP_LV.LT + 'NAV', p && this.latSrc === 'NAV' ? 1 : 0); this.set(AP_LV.LT + 'APP', p && this.latSrc === 'APP' ? 1 : 0);
    this.set(AP_LV.LT + 'BC', p && this.latSrc === 'BC' ? 1 : 0);                              // v1.75
    if (!p && num(AP_LV.BANK_LO) > 0.5) { setL(AP_LV.BANK_LO, 0); }                          // v1.75: power-up default high (TMJ AFCS)
    this.set(AP_LV.LT + 'FLCH', p && (flc || this.flcPend) && !vn ? 1 : 0); this.set(AP_LV.LT + 'STBY', p && lat === 1 ? 1 : 0);
    if (!p && (ap || yd) && now - (this.last['_offT'] || 0) > 2000) { this.last['_offT'] = now; if (ap) { K('AUTOPILOT_OFF'); } if (yd) { K('YAW_DAMPER_OFF'); } }
  }
}

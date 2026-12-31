/// <reference types="@microsoft/msfs-types/js/simvar" />
/// <reference types="@microsoft/msfs-types/js/datastorage" />
// DO328JET flight-test recorder (v0.25a, flight-model tuning).  the author sent the FlightGlobal 328JET flight test (July 1998: idle
// deceleration 300 -> 135 kt at 15,000 ft, full-power acceleration 135 -> 300 kt, cruise N1 / Mach points, idle descent, stalls) and chose
// "measure, then tune": this logs the sim's own numbers so drag, thrust lapse and flap lift can be fitted to the article in one pass.
// 2 Hz rows in memory (v1.19: 4 Hz, last 2.5 h; window.__ftRec = { cols, rows }, read from the Coherent debugger) and a 1 Hz copy persisted in 5-minute
// chunks (DataStorage DO328_FTREC_<n>, index DO328_FTREC_N) so a closed sim does not lose the flight.  Read-only: writes nothing to the sim.
// v0.25b note: GetStoredData / SetStoredData are not defined in the SystemsHost page, so the chunks are never written (caught) - the
// in-memory rows are the only copy: pull them (debugger) before the sim closes.  TEMPORARY: remove after the flight-model tuning (the author).
import { num } from '../shared/SimUtil';
import { STATIONS, fromStations } from '../shared/Wb';

const COLS = ['t', 'palt', 'ias', 'tas', 'mach_x1000', 'vs', 'n1a', 'n1b', 'cn1a', 'thra_lb', 'thrb_lb', 'ff_pph', 'wt_lb', 'aoa_x10',
  'pitch_x10', 'bank', 'flaps', 'gear', 'spoil', 'oat', 'lever', 'accz_x100', 'gnd',
  // v0.25c: autopilot diagnosis - sim mode bits (1 HDG, 2 NAV1, 4 APR, 8 GS arm, 16 GS, 32 FLC, 64 VS, 128 ALT lock, 256 ALT arm, 512 AP, 1024 FD),
  // our FMA (lat, lat armed, vert, vert armed), NAV 1 CDI / GSI
  'apbits', 'fma_lat', 'fma_larm', 'fma_vert', 'fma_varm', 'cdi', 'gsi',
  // v0.26a: flight-idle baseline for the FADEC model (N2, both levers) and the track pointer / wind check
  'n2a_x10', 'n2b_x10', 'lever2', 'hdg', 'trk', 'wdir', 'wspd',
  // v0.26b: 'lever' / 'lever2' are now the FADEC command; the thrust levers, controls (elevator / aileron % of travel, trim %), load factor,
  // body pitch / roll rate (deg/s), ground speed, brakes, ground spoiler state (GndSpoilerLogic: 0 off, 1 armed, 2 deployed)
  'tla1', 'tla2', 'elev', 'ail', 'trim', 'nz_x100', 'q_x10', 'p_x10', 'gs', 'brk', 'gsp',
  // v0.29: stall protection (1 shaker L, 2 shaker R, 4 pusher, 8 pusher armed), low speed band (shaker speed, PFD 1), flap angle
  'sps', 'vsw', 'flapdeg',
  // v0.58: FLCH check - IAS bug / sim FLC target, preselected altitude (slot 1), the sim's active altitude slot, FLC re-engages (ApLogic)
  'spd_bug', 'sel_alt', 'alt_slot', 'flc_reeng',
  // v0.69 (10,000 ft bust in VNAV, LNAV zig-zag): the FMS VNAV submode / target / V/S command, the sim's slot-3 target and V/S target, the
  // altitude arm, the selector-guard count; LNAV bank command and cross-track
  'vn_mode', 'vn_tgt', 'vn_vs', 'alt3', 'vs_var', 'sel_guard', 'fms_bank', 'xtk_x100', 'bank_ref',
  // v0.69b (GPWS nuisance alerts): radio altitude, EGPWS mode / PFD box / look-ahead state / airports in its runway data, voice playing (AURAL_IDS + 1)
  'ra', 'gp_mode', 'gp_ann', 'gp_terr', 'gp_napts', 'voice',
  // v0.71 (KDAB 2026-10-16 analysis: the D-> geometry, the hold and the speed phase could not be rebuilt): position, fuel flow per engine,
  // FMS desired track / speed / vertical deviation / TO distance, active leg, LNAV vector (+ 100 x transition mode), speed phase (0 DEP,
  // 1 CLB, 2 CRZ, 3 DES, 4 APP, 5 GA), VNAV flags (1 path segment, 2 hold, 4 speed descent, 8 hold exit, 16 suspended), our FLCH law's
  // V/S command and the sim-FLC fallback, the GA pitch command and the sim's pitch reference, bearing sources (BRG1 L + 4 BRG2 L + 16
  // BRG1 R + 64 BRG2 R), direct-to re-anchor count
  'lat_x1e5', 'lon_x1e5', 'ff1', 'ff2', 'dtk', 'fms_spd', 'vdev', 'to_dist_x10', 'fms_leg', 'fms_vec', 'fms_phase', 'fms_vnf',
  'flch_cmd', 'flch_sim', 'ga_pitch_x10', 'pitch_ref_x10', 'brg_src', 'dir_re',
  // v0.85c (KCVG-KCLE 2026-10-19 analysis): FADEC N1 targets (rating schedule) and the cabin altitude / differential pressure
  'n1tgt1', 'n1tgt2', 'cab_alt', 'cab_dp_x100',
  // v0.90 ILS laws (IlsLaw.ts): GS law V/S command, height above the beam, LOC cross-track, sim approach-hold fallback, GS error (deg x 1000)
  'gs_cmd', 'gs_hdev', 'loc_xtk', 'app_sim', 'gs_err_x1000',
  // v1.10 wing flex: our tip deflection (WingFlexLogic, mm) and the sim's own WING FLEX PCT:1 / :2 (x10) for comparison
  'wflex_mm', 'wfpct1_x10', 'wfpct2_x10',
  // v1.19 (flight-model sign-off, fm_signoff.py): rudder surface (% of travel), sideslip (deg x 10), body yaw rate (deg/s x 10), yaw damper,
  // yoke wheel / column and rudder pedal inputs (% of travel) - roll-rate, Dutch-roll and balloon runs need the pilot's input, not only the surface
  'rud', 'beta_x10', 'r_x10', 'yd', 'yokex', 'yokey', 'rped',
  // v1.24d (KMYR ILS 36 2026-10-25: the AP levelled at 577 ft with V/S -1,400 asked - the sim's own autopilot under-speed protection held
  // a level path, pitch ref = AoA, while IAS < 112.0 kt at flaps 32 / 30,400 lb): the sim's calculated autopilot speed limits (kt)
  'ap_vmin', 'ap_vmax',
  // v1.33 (KCAE 2026-10-26 VNAV dropout at 10,000 ft): why VNAV last went off (ApLogic VNAV_OFF: 1 VNAV, 2 VS, 3 ALT, 4 STBY, 5 pitch wheel
  // in VALT, 6 nav source, 7 GS, 8 LOC capture, 9 FGC power, 10 FMS VNAV unavailable 3 s, 11 TO/GA), the last FGP event (ApLogic
  // FGP_EV_CODE) and the FGP event counter - a mode change with no counter step did not come from the cockpit panel
  'vn_off', 'fgp_ev', 'fgp_n',
  // v1.34 (2026-10-25c pusher defeated by the hardware yoke): SpsLogic elevator-axis state + 10 x flags (0 not intercepted, 1 pass-through
  // verified, 2 blocked for the push, 3 released / pilot re-injected until verified, 4 the sim kept it blocked - re-injected for good; flags
  // 1 hardware not blocked during a push, 2 lease fail-safe tripped) and the pilot's stick from his axis events, % (-999 not known) -
  // while blocked 'elev' / 'yokey' show the pusher's command, not the yoke
  'sps_ax', 'sps_pil',
  // v1.83 (live session 2 squawks): NAV 1 / 2 active frequency (MHz x 100), FMS autotune mode flags (L:DO328_NAV_AUTO_n), PFD nav source
  // (L:DO328_NAVSRC_n, 0 = VOR / LOC), pedal NWS authority (deg), AP auto-trim (+-1 running), compressor stall state (0 / 1 prone / 2 surging)
  // and the EICAS ITT addition per engine (deg C)
  'nav1_x100', 'nav2_x100', 'nauto1', 'nauto2', 'navsrc1', 'navsrc2', 'nws_deg', 'atrim', 'stall1', 'stall2', 'ittadd1', 'ittadd2',
  // v1.89: the sim's ENGINE AUTO START / SHUTDOWN keys swallowed so far (AutoStartGuard), the FMS LN-8 heading-select hand-over count
  'autostart_n', 'hdgsel_n',
  // v1.90: AP elevator servo load (YokeLogic, = the elevator), auto-trim pitch gate holding, EL MISTRIM (+1 NOSE UP / -1 NOSE DN)
  'at_load_x1000', 'at_gate', 'mistrim',
  // v1.99T (take-off trim per CG): the sim's CG (CG PERCENT, % MAC x 10) and the W&B model's CG from the payload stations + fuel (shared/Wb
  // fromStations, % MAC x 10) - the calibration flight fits trim / elevator at V2 against them
  'cg_x10', 'cgw_x10'];
const APB: [string, number][] = [['AUTOPILOT HEADING LOCK', 1], ['AUTOPILOT NAV1 LOCK', 2], ['AUTOPILOT APPROACH HOLD', 4], ['AUTOPILOT GLIDESLOPE ARM', 8],
  ['AUTOPILOT GLIDESLOPE ACTIVE', 16], ['AUTOPILOT FLIGHT LEVEL CHANGE', 32], ['AUTOPILOT VERTICAL HOLD', 64], ['AUTOPILOT ALTITUDE LOCK', 128],
  ['AUTOPILOT ALTITUDE ARM', 256], ['AUTOPILOT MASTER', 512], ['AUTOPILOT FLIGHT DIRECTOR ACTIVE:1', 1024]];
const MAX_ROWS = 36000;                                  // v1.19: 4 Hz x 2.5 h (was 2 Hz x 2 h)
const ROW_MS = 250;
const CHUNK_S = 300;

export class FtRecorder {
  private t0 = -1; private last = 0; private lastP = 0;
  private rows: number[][] = [];
  private chunk: number[][] = []; private chunkN = 0; private chunkT = 0;
  constructor() {
    try { (window as unknown as { __ftRec: unknown }).__ftRec = { cols: COLS, rows: this.rows }; } catch (e) { /* no window */ }
    try { this.chunkN = parseInt(GetStoredData('DO328_FTREC_N') || '0', 10) || 0; } catch (e) { this.chunkN = 0; }
  }
  public update(now: number): void {
    if (now - this.last < ROW_MS) { return; }
    this.last = now;
    if (this.t0 < 0) { this.t0 = now; this.chunkT = now; }
    const r = [Math.round((now - this.t0) / 100) / 10, Math.round(num('PRESSURE ALTITUDE', 'feet')), Math.round(num('AIRSPEED INDICATED', 'knots') * 10) / 10,
      Math.round(num('AIRSPEED TRUE', 'knots') * 10) / 10, Math.round(num('AIRSPEED MACH', 'mach') * 1000), Math.round(num('VERTICAL SPEED', 'feet per minute')),
      Math.round(num('TURB ENG N1:1', 'percent') * 10) / 10, Math.round(num('TURB ENG N1:2', 'percent') * 10) / 10,
      Math.round(num('TURB ENG CORRECTED N1:1', 'percent') * 10) / 10, Math.round(num('TURB ENG JET THRUST:1', 'pounds')),
      Math.round(num('TURB ENG JET THRUST:2', 'pounds')), Math.round(num('TURB ENG FUEL FLOW PPH:1', 'pounds per hour') + num('TURB ENG FUEL FLOW PPH:2', 'pounds per hour')),
      Math.round(num('TOTAL WEIGHT', 'pounds')), Math.round(num('INCIDENCE ALPHA', 'degrees') * 10), Math.round(-num('PLANE PITCH DEGREES', 'degrees') * 10),
      Math.round(-num('PLANE BANK DEGREES', 'degrees')), Math.round(num('FLAPS HANDLE INDEX', 'number')), Math.round(num('GEAR HANDLE POSITION', 'bool')),
      Math.round(num('SPOILERS HANDLE POSITION', 'percent')), Math.round(num('AMBIENT TEMPERATURE', 'celsius') * 10) / 10,
      Math.round(num('GENERAL ENG THROTTLE LEVER POSITION:1', 'percent')), Math.round(num('ACCELERATION BODY Z', 'feet per second squared') * 100),
      num('SIM ON GROUND', 'bool') > 0.5 ? 1 : 0,
      APB.reduce((a, [n, b]) => a + (num(n, 'bool') > 0.5 ? b : 0), 0), num('L:DO328_FMA_LAT'), num('L:DO328_FMA_LAT_ARM'), num('L:DO328_FMA_VERT'),
      num('L:DO328_FMA_VERT_ARM'), Math.round(num('NAV CDI:1')), Math.round(num('NAV GSI:1')),
      Math.round(num('TURB ENG N2:1', 'percent') * 10), Math.round(num('TURB ENG N2:2', 'percent') * 10),
      Math.round(num('GENERAL ENG THROTTLE LEVER POSITION:2', 'percent')), Math.round(num('PLANE HEADING DEGREES MAGNETIC', 'degrees')),
      Math.round(num('GPS GROUND MAGNETIC TRACK', 'degrees')), Math.round(num('AMBIENT WIND DIRECTION', 'degrees')), Math.round(num('AMBIENT WIND VELOCITY', 'knots')),
      Math.round(num('L:DO328_TLA_1')), Math.round(num('L:DO328_TLA_2')), Math.round(num('ELEVATOR POSITION', 'position') * 100),
      Math.round(num('AILERON POSITION', 'position') * 100), Math.round(num('ELEVATOR TRIM PCT', 'percent over 100') * 100),
      Math.round(num('G FORCE', 'gforce') * 100), Math.round(num('ROTATION VELOCITY BODY X', 'degrees per second') * 10),
      Math.round(num('ROTATION VELOCITY BODY Z', 'degrees per second') * 10), Math.round(num('GROUND VELOCITY', 'knots')),
      Math.round(Math.max(num('BRAKE LEFT POSITION', 'percent'), num('BRAKE RIGHT POSITION', 'percent'))), num('L:DO328_GSP_STATE'),
      (num('L:DO328_SPS_SHAKER_L') > 0.5 ? 1 : 0) + (num('L:DO328_SPS_SHAKER_R') > 0.5 ? 2 : 0) + (num('L:DO328_SPS_PUSHER') > 0.5 ? 4 : 0) +
      (num('L:DO328_SPS_PUSHER_ARMED') > 0.5 ? 8 : 0), Math.round(num('L:DO328_SPS_VSW_1')), Math.round(num('TRAILING EDGE FLAPS LEFT ANGLE', 'degrees')),
      Math.round(num('AUTOPILOT AIRSPEED HOLD VAR', 'knots')), Math.round(num('AUTOPILOT ALTITUDE LOCK VAR:1', 'feet')),
      Math.round(num('AUTOPILOT ALTITUDE SLOT INDEX', 'number')), num('L:DO328_FLC_REENG_N'),
      Math.round(num('L:DO328_FMS_VN_MODE')), Math.round(num('L:DO328_FMS_VN_TGT')), Math.round(num('L:DO328_FMS_VN_VS')),
      Math.round(num('AUTOPILOT ALTITUDE LOCK VAR:3', 'feet')), Math.round(num('AUTOPILOT VERTICAL HOLD VAR:1', 'feet per minute')),
      num('L:DO328_VNAV_SELGUARD_N'), Math.round(num('L:DO328_FMS_BANK_CMD') * 10) / 10, Math.round(num('L:DO328_FMS_XTK') * 100),
      Math.round(num('AUTOPILOT BANK HOLD REF', 'degrees') * 10) / 10,
      Math.round(num('RADIO HEIGHT', 'feet')), num('L:DO328_GPWS_MODE'), num('L:DO328_GPWS_ANN'), num('L:DO328_GPWS_TERR'), num('L:DO328_GPWS_NAPTS'),
      num('L:DO328_AURAL_NOW_V'),
      Math.round(num('PLANE LATITUDE', 'degrees') * 1e5), Math.round(num('PLANE LONGITUDE', 'degrees') * 1e5),
      Math.round(num('TURB ENG FUEL FLOW PPH:1', 'pounds per hour')), Math.round(num('TURB ENG FUEL FLOW PPH:2', 'pounds per hour')),
      Math.round(num('L:DO328_FMS_DTK') * 10) / 10, Math.round(num('L:DO328_FMS_SPD')), Math.round(num('L:DO328_FMS_VDEV')), Math.round(num('L:DO328_FMS_TO_DIST') * 10),
      num('L:DO328_FMS_DBG_LEG'), num('L:DO328_FMS_DBG_VEC'), num('L:DO328_FMS_DBG_PHASE'), num('L:DO328_FMS_DBG_VNF'),
      Math.round(num('L:DO328_FLCH_CMD')), num('L:DO328_FLCH_SIM'), Math.round(num('L:DO328_FD_GA_PITCH') * 10),
      Math.round(-num('AUTOPILOT PITCH HOLD REF', 'degrees') * 10),
      num('L:DO328_BRG1_SRC_1') + 4 * num('L:DO328_BRG2_SRC_1') + 16 * num('L:DO328_BRG1_SRC_2') + 64 * num('L:DO328_BRG2_SRC_2'), num('L:DO328_FMS_DIR_RE_N'),
      Math.round(num('L:DO328_FADEC_N1TGT_1') * 10) / 10, Math.round(num('L:DO328_FADEC_N1TGT_2') * 10) / 10, Math.round(num('L:DO328_AIR_CAB_ALT')), Math.round(num('L:DO328_AIR_DP') * 100),
      Math.round(num('L:DO328_GS_CMD')), Math.round(num('L:DO328_GS_HDEV')), Math.round(num('L:DO328_LOC_XTK')), num('L:DO328_APP_SIM'),
      Math.round(num('NAV GLIDE SLOPE ERROR:1', 'degrees') * 1000),
      num('L:DO328_WFLEX_D_MM'), Math.round(num('WING FLEX PCT:1', 'percent') * 10), Math.round(num('WING FLEX PCT:2', 'percent') * 10),
      Math.round(num('RUDDER POSITION', 'position') * 100), Math.round(num('INCIDENCE BETA', 'degrees') * 10),
      Math.round(num('ROTATION VELOCITY BODY Y', 'degrees per second') * 10), num('AUTOPILOT YAW DAMPER', 'bool') > 0.5 ? 1 : 0,
      Math.round(num('YOKE X POSITION', 'position') * 100), Math.round(num('YOKE Y POSITION', 'position') * 100),
      Math.round(num('RUDDER PEDAL POSITION', 'position') * 100),
      Math.round(num('AUTOPILOT AIRSPEED MIN CALCULATED', 'knots') * 10) / 10, Math.round(num('AUTOPILOT AIRSPEED MAX CALCULATED', 'knots') * 10) / 10,
      num('L:DO328_VNAV_OFF_WHY'), num('L:DO328_DBG_FGP_EV'), num('L:DO328_DBG_FGP_N'),
      num('L:DO328_SPS_AXIS'), Math.round(num('L:DO328_SPS_PILOT_ELEV')),
      Math.round(num('NAV ACTIVE FREQUENCY:1', 'MHz') * 100), Math.round(num('NAV ACTIVE FREQUENCY:2', 'MHz') * 100),
      num('L:DO328_NAV_AUTO_1'), num('L:DO328_NAV_AUTO_2'), num('L:DO328_NAVSRC_1'), num('L:DO328_NAVSRC_2'),
      Math.round(num('L:DO328_NWS_MAX_DEG') * 10) / 10, num('L:DO328_AP_AUTOTRIM'), num('L:DO328_ENG_STALL_1'), num('L:DO328_ENG_STALL_2'),
      Math.round(num('L:DO328_ENG_ITT_ADD_1')), Math.round(num('L:DO328_ENG_ITT_ADD_2')),
      num('L:DO328_AUTOSTART_BLOCKED_N'), num('L:DO328_FMS_HDGSEL_N'),
      Math.round(num('L:DO328_AP_SERVO_LOAD') * 1000), num('L:DO328_AP_AUTOTRIM_GATE'), num('L:DO328_AP_MISTRIM'),
      Math.round(num('CG PERCENT', 'percent over 100') * 1000), this.cgW()];
    this.rows.push(r); if (this.rows.length > MAX_ROWS) { this.rows.splice(0, this.rows.length - MAX_ROWS); }
    if (now - this.lastP >= 1000) { this.lastP = now; this.chunk.push(r); }
    if (now - this.chunkT >= CHUNK_S * 1000) { this.flush(now); }
  }
  /** persist the 1 Hz chunk (5 min) - the debugger can read DO328_FTREC_<1..N> after a sim restart */
  /** v1.99T: W&B model CG (% MAC x 10) from the payload stations + total fuel */
  private cgW(): number {
    const st = STATIONS.map((_, i) => num(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds') || 0);
    return Math.round(fromStations(st, num('FUEL TOTAL QUANTITY WEIGHT', 'pounds') || 0).mac * 10);
  }
  private flush(now: number): void {
    this.chunkT = now;
    if (!this.chunk.length) { return; }
    try {
      this.chunkN++;
      SetStoredData(`DO328_FTREC_${this.chunkN}`, JSON.stringify({ at: new Date().toISOString(), cols: COLS, rows: this.chunk }));
      SetStoredData('DO328_FTREC_N', String(this.chunkN));
    } catch (e) { /* storage unavailable */ }
    this.chunk = [];
  }
}

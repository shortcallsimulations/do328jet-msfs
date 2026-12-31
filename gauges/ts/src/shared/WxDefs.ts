// DO328JET - weather radar (Primus 660) and EGPWS terrain display definitions (traffic + weather build, 2026-10-09; the author: 'Traffic +
// weather').  Shared by the MFDs, the PFDs (arc + WX format) and the systems host; no msfs-sdk import.
// Sources: TMJ 34 Navigation ch. 16 (Primus 660: modes STBY / TEST / WX / GMAP, power-up defaults, WAIT 45 s, forced standby on the
// ground, RCT, sector 120 / 60, target alert, colour levels table 16.6.6.1), ch. 17.6 - 17.8 (EGPWS MFD mode field Fig. 87, TERR / RADAR
// toggle Fig. 89, DISPLAY menu Fig. 90, TEST menu Fig. 91, pop-up 10 NM, terrain inhibit), Fig. 83 (EGPWS colour coding), TMJ 31 Fig. 49
// (RADAR / RADAR SUB menus), QRH bus equipment list (weather radar 'F5' on DC NON ESS BUS 1).

/** per MFD side n (1 / 2): the radar controls of that side's RADAR menus (each side is independently controllable, 16.1) */
export const WX = {
  mode: (n: number): string => `L:DO328_WX${n}_MODE`,      // 0 STBY (power-up), 1 TEST, 2 WX, 3 GMAP
  gain: (n: number): string => `L:DO328_WX${n}_GAIN`,      // 0 = preset (power-up), 5 .. 100 = variable gain %
  tilt: (n: number): string => `L:DO328_WX${n}_TILT`,      // antenna tilt, deg (+ up), -15 .. +15 in 0.5 steps (INFERRED P-660 range)
  sect: (n: number): string => `L:DO328_WX${n}_SECT`,      // 0 = 120 deg (power-up), 1 = 60 deg
  tgt: (n: number): string => `L:DO328_WX${n}_TGT`,        // target alert armed (power-up off)
  rct: (n: number): string => `L:DO328_WX${n}_RCT`,        // REACT (power-up off)
  /** systems host: radar (RTA) powered / magnetron warm-up (45 s, 16.6.4) done */
  PWR: 'L:DO328_WXR_PWR', WARM: 'L:DO328_WXR_WARM',
} as const;
/** MFD DISPLAY menu state per side: radar display enable / GPWS map enable (TERR / RADAR toggle, Fig. 89), PFD FD / cross pointer */
export const DSP = {
  radar: (n: number): string => `L:DO328_MFD${n}_RADAR`,
  terr: (n: number): string => `L:DO328_MFD${n}_TERR`,
  fdOff: (n: number): string => `L:DO328_PFD${n}_FD_OFF`,
  cp: (n: number): string => `L:DO328_PFD${n}_CP`,
} as const;

export type WxState = 'FAIL' | 'WAIT' | 'STBY' | 'FSBY' | 'TEST' | 'WX' | 'GMAP';
export const WX_MODES = ['STBY', 'TEST', 'WX', 'GMAP'];
/** what side n's radar does: no power / no data = FAIL (amber 'WX', 16.8.2), WAIT (warm-up), the selected mode, or FSBY on the ground
 *  unless BOTH MFD radar menus select an operating mode (16.6.2: 'When on the ground, the weather radar does not work unless both MFD
 *  RADAR menus have the radar in an operating mode (TEST, WX, GMAP)'; 16.6.5 forced standby by the WOW switch) */
export function wxState(sel: number, other: number, onGround: boolean, pwr: boolean, warm: boolean): WxState {
  if (!pwr) { return 'FAIL'; }
  if (!warm) { return 'WAIT'; }
  if (sel <= 0) { return 'STBY'; }
  if (onGround && other <= 0) { return 'FSBY'; }
  return (WX_MODES[sel] || 'STBY') as WxState;
}
/** radar ranges (target alert table 16.6.6.8: 10 / 25 / 50 / 100 / 200 / 300 NM): the radar picture follows the MFD range up to 300 NM
 *  (INFERRED: no picture at 500 / 1000 NM) */
export const WX_MAX_RANGE = 300;

/** WX colour levels (16.6.6.1 table, rainfall rate mm/h): 0 black < 1, 1 green 1-4, 2 yellow 4-12, 3 red 12-52, 4 magenta > 52 */
export const WX_LEVELS: [string, number][] = [['#00000000', 1], ['#00C800FF', 4], ['#F0E600FF', 12], ['#F00000FF', 52], ['#F000F0FF', 52]];
/** variable gain (APPROXIMATE - the sim has no receiver model): the level thresholds scale with (100 / gain)^1.5; preset = calibrated */
export function wxLevels(gainPct: number): [string, number][] {
  const k = gainPct > 0 ? Math.pow(100 / Math.max(5, gainPct), 1.5) : 1;
  return WX_LEVELS.map(([c, r]) => [c, r * k] as [string, number]);
}
/** ground map (16.6.6.2: 'cyan, yellow, and magenta' with increasing reflectivity) - APPROXIMATE: the sim has no ground returns, the map
 *  colours the terrain by elevation (water black, low ground cyan, high ground yellow, mountains magenta), feet MSL */
export function gmapColor(elevFt: number): string { return elevFt < 1500 ? '#0A8C9A' : elevFt < 5000 ? '#A89A00' : '#A0007A'; }

/** EGPWS terrain colours relative to the aircraft altitude (Fig. 83 / Honeywell EGPWS 'EGPWS color coding', the author's sheet 2026-10-09):
 *  > +2000 ft red (high density), +1000..+2000 yellow (high density), -500 (-250 with the gear down)..+1000 yellow (low density),
 *  -1000..-500 green (high density), -2000..-1000 green (low density), below black.  v0.34 (the author: 'more like the DO328 style display (not
 *  as high def)', Honeywell 'Terrain threat on WX display' picture): the picture is drawn in these colours UNDER a fixed dot screen
 *  (WxView), so each band shows as dots; density is approximated by brightness - high density full colour, low density ~60 %
 *  (APPROXIMATE: one dot screen for all bands).  Caution / warning: terrain from 250 ft below the aircraft up solid yellow / solid red
 *  (the dot screen is lifted while an alert is on - APPROXIMATE stand-in for the look-ahead caution / warning areas, Fig. 82). */
export function egpwsColor(rel: number, gearDown: boolean, alert: number): string {
  if (alert >= 3 && rel >= -250) { return '#E00000'; }
  if (alert === 2 && rel >= -250) { return '#E6D200'; }
  if (rel > 2000) { return '#FF1C10'; }
  if (rel > 1000) { return '#F2EC00'; }
  if (rel > (gearDown ? -250 : -500)) { return '#9A9400'; }
  if (rel > -1000) { return '#00E61E'; }
  if (rel > -2000) { return '#008A12'; }
  return '#000000';
}

/** EGPWS mode field (TMJ 34 17.6.1, Fig. 87): line 1 'TERR', line 2 by priority TEST (red) / FAIL (amber) / INHIB (cyan) / - (cyan, map
 *  shown); null = nothing */
export function terrField(test: boolean, gpwsOk: boolean, inhib: boolean, mapShown: boolean): { l2: string; col: 'red' | 'amber' | 'cyan' } | null {
  if (test) { return { l2: 'TEST', col: 'red' }; }
  if (!gpwsOk) { return { l2: 'FAIL', col: 'amber' }; }
  if (inhib) { return { l2: 'INHIB', col: 'cyan' }; }
  if (mapShown) { return { l2: '', col: 'cyan' }; }
  return null;
}
/** TERR / RADAR toggle (Fig. 89): power-up = radar on / map off -> map on / radar off -> both off -> radar on */
export function terrRadarNext(radar: boolean, terr: boolean): [boolean, boolean] {
  if (radar && !terr) { return [false, true]; }
  if (terr) { return [false, false]; }
  return [true, false];
}

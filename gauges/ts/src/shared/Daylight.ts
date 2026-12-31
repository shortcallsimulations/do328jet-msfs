/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - daylight factor for printed (non-backlit) instrument faces (v0.22, 2026-10-07).
// The sim draws VCockpit pages through the emissive channel only, so a painted dial (standby horizon / altimeter) has to fake being
// lit by the sun.  v0.20/0.21 used AMBIENT LIGHT SENSOR, which reads 0 in the sim -> the dials sat at the 6 % floor (dark, 'tinted')
// until the STBY lights came on (the author, v0.21 bug report).  Now: solar elevation at the aircraft from zulu time, day of year and
// position (NOAA low-accuracy formulae, +-1 deg - plenty for a brightness ramp).
//   factor 0 below -6 deg (civil dusk) .. 1 above +8 deg (ESTIMATED ramp), smoothstep.
const D2R = Math.PI / 180;
const num = (n: string, u: string): number => { const v = SimVar.GetSimVarValue(n, u) as number; return typeof v === 'number' && isFinite(v) ? v : 0; };

/** solar elevation (deg) at the aircraft */
export function sunElevation(): number {
  const doy = num('E:ZULU DAY OF YEAR', 'number') || 172;
  const utcH = num('E:ZULU TIME', 'seconds') / 3600;
  const lat = num('PLANE LATITUDE', 'degree latitude'), lon = num('PLANE LONGITUDE', 'degree longitude');
  const g = 2 * Math.PI / 365 * (doy - 1 + (utcH - 12) / 24);     // fractional year (rad)
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g)
    - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const tst = utcH * 60 + eot + 4 * lon;                          // true solar time, minutes
  const ha = (tst / 4 - 180) * D2R;
  const se = Math.sin(lat * D2R) * Math.sin(decl) + Math.cos(lat * D2R) * Math.cos(decl) * Math.cos(ha);
  return Math.asin(Math.max(-1, Math.min(1, se))) / D2R;
}

/** 0 (night) .. 1 (day) */
export function daylight(): number {
  const t = Math.max(0, Math.min(1, (sunElevation() + 6) / 14));
  return t * t * (3 - 2 * t);
}

// v0.33c (the author: 'I'd like you to remove whatever auto dim feature you have. If I move the time slider quickly the screens go from looking
// great for a split second before they dim to washed out'): photocell() removed - the pages follow their knobs only; the day / night
// difference is the sim's own emissive day multiplier on the screen and lamp materials (msfs_export GAUGE_DAY / LIT_DAY,
// ASOBO_material_emissive).  sunElevation() / daylight() are kept for reference, unused.
// v0.89b: daylight() is used again by the standby gauge (StbyInstrument.ts) as the sunlight on its PRINTED dials, computed every frame
// (no cache - the v0.33c time-slider lag came from the photocell's 2 s cache); the screens still follow their knobs only.

/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD SYSTEM 3/3 -> SENSOR DATA page (page pass, 2026-10-07).
// Layout: TMJ Air Conditioning Fig. 53 measured on page_sensor_data_active.png; word formats: TMJ Fuel Fig. 28 (bit legends),
// sys/ref/pages_sys23.md section 6.  Everything white, condensed bold (emulated with a horizontal text scale KX); column divider white
// as in both TMJ drawings.  Each row: octal ARINC-429 label, then data bits #25 .. #11 MSB first plus a 16th digit that is always 1
// (INFERRED constant), grouped 4-4-4-4.
// Live words: fuel quantity / status (sim tank quantities split into feeder / inner / outer, INFERRED) and NORMAL ANTISKID 202 / 350.
// CPCS 057, GPWS 350 / 351 and PROXI 270-301 have no bit legend in the sources: the healthy patterns of Fig. 53 are shown as constants.
import { SysPage } from '../SysPages';
import { C, FONT, FW, S, X, Y, line, num, setT, svg } from '../DuKit';

// ---- values with no source yet (raw data-field bits: bit 0 = ARINC bit #11)
const FUEL_STAT = ['L:DO328_FUEL_STAT_L', 'L:DO328_FUEL_STAT_R'];   // NEW (no source yet) words 272 / 270 fault bits #11..#21 (1 = fault)
const FUEL_XMTR = ['L:DO328_FUEL_XMTR_L', 'L:DO328_FUEL_XMTR_R'];   // NEW (no source yet) words 273 / 271 transmitter fault bits #11..#19
const FUEL_PRESEL = 'L:DO328_FUEL_PRESEL';                        // NEW (no source yet) refuel preselected quantity, lb (word 275)
const ASKID_202 = 'L:DO328_ASKID_202';   // NEW (no source yet) #11 NORM SYS FAIL, #12 NORM SYS DEG, #13 BTMS, #14 AUTO SPOILER FAILED
const ASKID_350 = 'L:DO328_ASKID_350';   // NEW (no source yet) #11-#14 LO/LI/RI/RO servo valve, #15-#18 wheel-speed sensors, #19 WOW, #20 ASCU, #21 DNLOCK

const KX = 0.85, KD = 0.95, FS = S(0.029);   // condensed bold, cap ~0.021 H (labels KX; the art's digits are wider: KD)
const ROW = 0.02283;
const GX = [[0.183, 0.264, 0.343, 0.422], [0.603, 0.682, 0.762, 0.841]];   // nibble group x, left / right column
const LBLX = [0.102, 0.523];
// tank capacities, US gal (msfs/make_cfg.py: wing group 599.9 = inner 353.7 + outer 217.9 + feeder 28.3, TCDS)
const CAP_FEED = 28.3, CAP_INNER = 353.7;

function ctext(p: Element, xn: number, yn: number, t: string, k = KX): SVGTextElement {
  const g = svg('g', { transform: `translate(${X(xn).toFixed(1)} ${Y(yn).toFixed(1)}) scale(${k} 1)` }, p);
  const e = svg('text', { x: 0, y: 0, fill: C.white, 'font-family': FONT, 'font-size': FS, 'font-weight': FW, 'text-anchor': 'start', 'dominant-baseline': 'central' }, g);
  e.textContent = t.replace(/  /g, '  '); return e;
}
/** data field (bit 0 = #11) -> 4 nibble strings: #25..#22, #21..#18, #17..#14, #13 #12 #11 + constant 1 */
function nibbles(v: number): string[] {
  let s = '';
  for (let b = 14; b >= 0; b--) { s += (v >> b) & 1 ? '1' : '0'; }
  s += '1';
  return [s.substring(0, 4), s.substring(4, 8), s.substring(8, 12), s.substring(12, 16)];
}
const enc = (v: number, lsb: number, bits: number): number => Math.max(0, Math.min((1 << bits) - 1, Math.round(v / lsb)));

export class SensorPage implements SysPage {
  public g: SVGGElement;
  private words: Record<string, SVGTextElement[]> = {};

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    line(g, X(0.510), Y(0.035), X(0.510), Y(0.870), C.white, Math.max(2, S(0.0028)));
    const head = (c: number, y: number, t: string): void => { ctext(g, LBLX[c], y, t); };
    /** one ARINC word row: label + 4 nibble groups (key 'L261' etc. for the live words) */
    const row = (c: number, y: number, lbl: string, val: string | null): SVGTextElement[] => {
      ctext(g, LBLX[c], y, lbl);
      const v = val ? val.split(' ') : ['', '', '', ''];
      return GX[c].map((x, i) => ctext(g, x, y, v[i], KD));
    };
    // ================================================================ LEFT
    head(0, 0.049, 'L  FUEL  QTY'); head(0, 0.074, 'LBL');
    ['261', '262', '263', '265', '272', '273', '275'].forEach((l, i) => { this.words['L' + l] = row(0, 0.099 + i * ROW, l, null); });
    head(0, 0.287, 'CPCS  CONTROLLER'); head(0, 0.314, 'LBL');
    row(0, 0.340, '057', '0000 0000 0000 0001');          // art draws the value offset down / right (0.350, x 0.20) - normalised
    head(0, 0.389, 'NORMAL ANTISKID'); head(0, 0.417, 'LBL');
    this.words.A202 = row(0, 0.446, '202', null);
    this.words.A350 = row(0, 0.474, '350', null);
    // PROXI (PSEU) words, healthy pattern of Fig. 53 (both boxes identical)
    const PROXI: [string, string][] = [['270', '0000 0011 0011 1001'], ['271', '0000 0000 0000 0011'], ['272', '0000 0000 0110 0001'],
      ['273', '1111 1110 0000 0001'], ['274', '0110 0010 0000 0111'], ['275', '1111 1100 1010 1111'], ['276', '0010 1011 1111 1001'],
      ['277', '1111 0011 1111 1111'], ['300', '1010 1111 1111 1111'], ['301', '0000 0000 0000 0001']];
    head(0, 0.527, 'L  PROXI  BOX'); head(0, 0.553, 'LBL');
    PROXI.forEach(([l, v], i) => row(0, 0.579 + i * 0.02278, l, v));
    // ================================================================ RIGHT
    head(1, 0.050, 'R  FUEL  QTY'); head(1, 0.075, 'LBL');
    ['256', '257', '260', '264', '270', '271'].forEach((l, i) => { this.words['R' + l] = row(1, 0.100 + i * ROW, l, null); });
    head(1, 0.287, 'GPWS'); head(1, 0.314, 'LBL');
    row(1, 0.342, '350', '0000 0000 0001 0001'); ctext(g, GX[1][0], 0.364, '0000', KD);   // continuation line as drawn
    row(1, 0.387, '351', '0000 0000 0000 0001'); ctext(g, GX[1][0], 0.410, '0000', KD);
    head(1, 0.530, 'R  PROXI  BOX'); head(1, 0.555, 'LBL');
    PROXI.forEach(([l, v], i) => row(1, 0.579 + i * 0.02289, l, v));
  }

  private put(key: string, v: number): void {
    const n = nibbles(v), e = this.words[key];
    for (let i = 0; i < 4; i++) { setT(e[i], n[i]); }
  }

  public update(): void {
    // ---------------------------------------------------------------- fuel quantity words (lb).  The sim has one tank per wing: split
    // into feeder (kept full until the wing tanks are empty), inner, outer (outer used first) - INFERRED
    const lbGal = num('FUEL WEIGHT PER GALLON', 'pounds') || 6.7;
    const side = (c: 0 | 1, tank: string, k: string[]): void => {
      const tot = Math.max(0, num(`FUEL TANK ${tank} MAIN QUANTITY`, 'gallons') * lbGal);
      const F = CAP_FEED * lbGal, feed = Math.min(tot, F), rest = Math.max(0, tot - feed);
      const inner = Math.min(rest, CAP_INNER * lbGal), outer = Math.max(0, rest - inner);
      this.put(k[0], enc(feed, 1, 8));                       // feeder: #11 = 1 lb .. #18 = 128 lb
      this.put(k[1], enc(outer, 4, 9));                      // outer: #11 = 4 lb .. #19 = 1024 lb
      this.put(k[2], enc(inner, 4, 10));                     // inner: #11 = 4 lb; #20 used as well (2370 lb tank > 2044 lb field) - INFERRED
      this.put(k[3], enc(tot, 4, 10));                       // wing total: #11 = 4 lb .. #20 = 2048 lb
      const low = feed < 0.9 * F ? 1 << 10 : 0;               // #21 feeder tank minus 10 % low (INFERRED threshold)
      this.put(k[4], (Math.round(num(FUEL_STAT[c])) & 0x3FF) | low);
      this.put(k[5], Math.round(num(FUEL_XMTR[c])) & 0x1FF);
    };
    side(0, 'LEFT', ['L261', 'L262', 'L263', 'L265', 'L272', 'L273']);
    side(1, 'RIGHT', ['R256', 'R257', 'R260', 'R264', 'R270', 'R271']);
    this.put('L275', enc(num(FUEL_PRESEL), 1, 13));          // preselect fuel qty: #11 = 1 .. #23 = 4096
    // ---------------------------------------------------------------- normal anti-skid (ASCU): 202 status, 350 faults (1 = fail)
    const armed = num('L:DO328_GSP_STATE') >= 1 ? 1 << 4 : 0;        // #15 AUTOSPOILER ON (INFERRED: ground spoilers armed - v0.26b GndSpoilerLogic)
    this.put('A202', (Math.round(num(ASKID_202)) & 0xF) | armed);
    this.put('A350', Math.round(num(ASKID_350)) & 0x7FF);
  }
}

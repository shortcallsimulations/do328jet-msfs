/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - MFD SYSTEM 3/3 -> SYS MAINT page (page pass, 2026-10-07).
// Layout: TMJ Ice & Rain Fig. 41 (complete layout incl. the ECS group) measured on page_sysmaint_ice41_active.png; meanings:
// sys/ref/pages_sys23.md section 5.  Two text columns split by a cyan line; group headers always white; every message line has a
// FIXED slot and is drawn only while its condition is active (INFERRED display rule).  The art uses a condensed bold face: the text
// is drawn with a horizontal scale (KX) so the line lengths match the figure.
// Not built here: the MAX BRAKE TEMP RESET sub-menu (second push of SYS MAINT with WOW, section 7) - belongs to the MFD menu.
import { SysPage } from '../SysPages';
import { APU, FAIL } from '../../shared/LVars';
import { C, FONT, FW, S, X, Y, fillText, line, num, setA, setT, show, svg } from '../DuKit';

// ---- maintenance flags with no source yet.  Group bit masks: bit n = n-th message line of that group in display order (below).
const M_FUEL = 'L:DO328_MAINT_FUEL';     // NEW (no source yet) 1 L TRANSFER LOW, 2 R TRANSFER LOW, 4 L FILTER BYPASS, 8 R FILTER BYPASS, 16 L MOTFLOW NRV FAIL, 32 R ...
const XFER_MON = ['L:DO328_MAINT_XFER_MON_L', 'L:DO328_MAINT_XFER_MON_R'];   // NEW (no source yet) last transfer-monitor pass, MMDDYY number (0 = none)
const M_CPCS = 'L:DO328_MAINT_CPCS';     // v0.50 CpcsLogic: 1 BACKUP INSTRUMENTS (amber), 2 AUTO CTRL MAINT (blue)
const M_OXY = 'L:DO328_MAINT_OXY';       // v0.50 OxyLogic (always 0: QTY ACCURACY has no definition in the documents) 1 QTY ACCURACY (blue)
const M_ECS = 'L:DO328_MAINT_ECS';       // v0.50 BleedLogic (OVHT 3, 350 C upstream of the MD PRSOV): 1 L HP OVERHEAT, 2 R HP OVERHEAT
const M_HYD = 'L:DO328_MAINT_HYD';       // NEW (no source yet) 1 ANTISKID MAINT, 2 PROXI MAINT
const M_FCTL = 'L:DO328_MAINT_FCTL';     // NEW (no source yet) 1 ELEV TRIM MOT FAIL, 2 RUDDER LIMIT FAIL, 4 GND SPOILER FAIL
const M_ENG = 'L:DO328_MAINT_ENG';       // NEW (no source yet) 1 L MAIN OIL FILT, 2 R MAIN OIL FILT, 4 L ENG CHIPS DETECT, 8 R ENG CHIPS DETECT
const M_ICE = 'L:DO328_MAINT_ICE';       // NEW (no source yet) bits 0..13 = L/R SWDW TEMP, L/R FWDW TEMP, L/R INTAKE ICE PRSS, L/R CONE ICE POS SW,
                                         //   L/R TTO PROBE 1 FAIL, L/R TTO PROBE 2 FAIL, L/R BLEED OVTEMP
const BRK_MAX = ['L:DO328_BRK_MAX_LOUT', 'L:DO328_BRK_MAX_LINB', 'L:DO328_BRK_MAX_RINB', 'L:DO328_BRK_MAX_ROUT'];   // NEW (no source yet) latched max, deg C
/** brake max-temperature line amber from this value (T-LG Fig 81 per the spec; the TMJ art and CH p27 imply 416 C - open point) */
const BRK_AMBER = 226;

const KX = 0.86;                         // condensed-face emulation (horizontal scale of every text)
const FS = S(0.026);
const LX = 0.069, LM = 0.104, RX = 0.572, RM = 0.607;   // column / message x (L / R prefix in its own sub-column)

/** condensed text: a <g> carries translate + scale(KX, 1), the text sits at its origin */
function ctext(p: Element, xn: number, yn: number, t: string, fill: string, anchor = 'start'): SVGTextElement {
  const g = svg('g', { transform: `translate(${X(xn).toFixed(1)} ${Y(yn).toFixed(1)}) scale(${KX} 1)` }, p);
  const e = svg('text', { x: 0, y: 0, fill, 'font-family': FONT, 'font-size': FS, 'font-weight': FW, 'text-anchor': anchor, 'dominant-baseline': 'central' }, g);
  fillText(e, t.replace(/  /g, ' \u00a0')); return e;   // double space = wider word gap of the art (nbsp survives)
}

interface Msg { g: SVGGElement; on: (m: Record<string, number>) => boolean; }

export class SysMaintPage implements SysPage {
  public g: SVGGElement;
  private msgs: Msg[] = [];
  private mon: { g: SVGGElement; d: SVGTextElement }[] = [];
  private brk: { t: SVGTextElement[] }[] = [];

  constructor(p: Element) {
    const g = this.g = svg('g', {}, p);
    line(g, X(0.504), Y(0.044), X(0.504), Y(0.869), C.cyan, Math.max(2, S(0.0028)));
    const head = (x: number, y: number, t: string): void => { ctext(g, x, y, t, C.white); };
    /** fixed-slot message: optional L/R prefix in the sub-column, text at the message x */
    const msg = (x: number, xm: number, y: number, side: string, t: string, col: string, on: Msg['on']): void => {
      const mg = svg('g', {}, g);
      if (side) { ctext(mg, x, y, side, col); ctext(mg, xm, y, t, col); } else { ctext(mg, x, y, t, col); }
      show(mg, false); this.msgs.push({ g: mg, on });
    };
    const bit = (k: string, b: number): Msg['on'] => (m) => ((m[k] >> b) & 1) === 1;
    // ================================================================ LEFT column
    head(LX, 0.068, 'FUEL');
    for (let i = 0; i < 2; i++) {                                     // TRANSFER MON + date (green)
      const mg = svg('g', {}, g);
      ctext(mg, LX, 0.093 + i * 0.0255, i ? 'R' : 'L', C.green); ctext(mg, LM, 0.093 + i * 0.0255, 'TRANSFER  MON', C.green);
      const d = ctext(mg, 0.451, 0.093 + i * 0.0255, '', C.green, 'end');
      show(mg, false); this.mon.push({ g: mg, d });
    }
    const fuel: [string, string][] = [['L', 'TRANSFER  LOW'], ['R', 'TRANSFER  LOW'], ['L', 'FILTER BYPASS'], ['R', 'FILTER BYPASS'],
      ['L', 'MOTFLOW NRV FAIL'], ['R', 'MOTFLOW NRV FAIL']];
    fuel.forEach(([s, t], i) => msg(LX, LM, 0.144 + i * 0.0249, s, t, C.amber, bit(M_FUEL, i)));
    head(LX, 0.316, 'CPCS');
    msg(LX, LM, 0.340, '', 'BACKUP  INSTRUMENTS', C.amber, bit(M_CPCS, 0));
    msg(LX, LM, 0.365, '', 'AUTO  CTRL  MAINT', C.cyan, bit(M_CPCS, 1));
    head(LX, 0.400, 'OXYGEN');
    msg(LX, LM, 0.425, '', 'QTY  ACCURACY', C.cyan, bit(M_OXY, 0));
    head(LX, 0.467, 'ELECTR');
    msg(LX, LM, 0.492, '', 'TRU  FAIL', C.amber, (m) => m.tru > 0.5);
    head(LX, 0.533, 'ECS');
    msg(LX, LM, 0.558, '', 'L HP OVERHEAT', C.amber, bit(M_ECS, 0));
    msg(LX, LM, 0.582, '', 'R HP OVERHEAT', C.amber, bit(M_ECS, 1));
    head(LX, 0.627, 'HYDRAULICS');
    msg(LX, LM, 0.652, '', 'ANTISKID  MAINT', C.amber, bit(M_HYD, 0));
    msg(LX, LM, 0.677, '', 'PROXI  MAINT', C.amber, bit(M_HYD, 1));
    head(LX, 0.712, 'MAX  BRAKE  TEMPERATURES');
    ['LOUT', 'LINB', 'RINB', 'ROUT'].forEach((t, i) => {               // always shown: label, value (right-aligned), deg C
      const y = 0.736 + i * 0.0249;
      this.brk.push({ t: [ctext(g, LX, y, t, C.white), ctext(g, 0.197, y, '', C.white, 'end'), ctext(g, 0.204, y, '°C', C.white)] });
    });
    // ================================================================ RIGHT column
    head(RX, 0.067, 'FLIGHT  CONTROLS');
    msg(RX, RM, 0.092, '', 'ELEV  TRIM  MOT  FAIL', C.amber, bit(M_FCTL, 0));
    msg(RX, RM, 0.117, '', 'RUDDER  LIMIT  FAIL', C.amber, bit(M_FCTL, 1));
    msg(RX, RM, 0.142, '', 'GND  SPOILER  FAIL', C.amber, bit(M_FCTL, 2));
    head(RX, 0.183, 'APU');                                             // ECU shutdown / limit cause (APU.CAUSE 1..5)
    ['OVERSPEED', 'OVERTEMP  EGT', 'OVERCURRENT  ECU', 'OIL  PRESS  LOW', 'OIL  TEMP  HIGH']
      .forEach((t, i) => msg(RX, RM, 0.208 + i * 0.025, '', t, C.amber, (m) => m.apu === i + 1));
    head(RX, 0.351, 'ENGINE');
    [['L', 'MAIN OIL FILT'], ['R', 'MAIN OIL FILT'], ['L', 'ENG CHIPS DETECT'], ['R', 'ENG CHIPS DETECT']]
      .forEach(([s, t], i) => msg(RX, RM, 0.378 + i * 0.0257, s, t, C.amber, bit(M_ENG, i)));
    head(RX, 0.497, 'ICE  PROTECT');
    ['SWDW  TEMP', 'FWDW  TEMP', 'INTAKE ICE PRSS', 'CONE ICE POS SW', 'TTO PROBE 1 FAIL', 'TTO PROBE 2 FAIL', 'BLEED OVTEMP']
      .forEach((t, k) => [0, 1].forEach(s => {
        const i = 2 * k + s;
        msg(RX, RM, 0.521 + i * 0.025, s ? 'R' : 'L', t, C.amber, bit(M_ICE, i));
      }));
  }

  public update(): void {
    const m: Record<string, number> = {
      [M_FUEL]: num(M_FUEL), [M_CPCS]: num(M_CPCS), [M_OXY]: num(M_OXY), [M_ECS]: num(M_ECS), [M_HYD]: num(M_HYD),
      [M_FCTL]: num(M_FCTL), [M_ENG]: num(M_ENG), [M_ICE]: num(M_ICE),
      tru: num(FAIL.TRU), apu: Math.round(num(APU.CAUSE)),
    };
    for (const k of Object.keys(m)) { m[k] = Math.round(m[k]) | 0; }
    m.tru = num(FAIL.TRU);
    for (const x of this.msgs) { show(x.g, x.on(m)); }
    // transfer monitor: green line with the date of the last successful check (MMDDYY, INFERRED format)
    this.mon.forEach((x, i) => {
      const d = Math.round(num(XFER_MON[i]));
      show(x.g, d > 0); if (d > 0) { setT(x.d, String(d).padStart(6, '0')); }
    });
    // max brake temperatures (FWC record), whole line white / amber
    this.brk.forEach((b, i) => {
      const t = Math.round(num(BRK_MAX[i])), col = t >= BRK_AMBER ? C.amber : C.white;
      setT(b.t[1], String(t)); b.t.forEach(e => setA(e, 'fill', col));
    });
  }
}

// DO328JET FMS - CD-810 CDU character grid (FMZ-2000 POM A28-1146-133 sec. 3: 9 lines x 24 characters, line 1 = title,
// line 9 = scratchpad, two character sizes; colours table 3-2).  Pages write into this grid; the renderer (CduRenderer.ts) draws it,
// the benches print it (toText).  Zeros are drawn slashed by the renderer, letter O is not.
export const COLS = 24, ROWS = 9;
/** colours: w white (titles, prompts), g green (lateral, index selections), c cyan (vertical, atmospheric), m magenta (TO),
 *  y yellow (FROM), o orange (flight plan names), a amber (alerting) */
export type Col = 'w' | 'g' | 'c' | 'm' | 'y' | 'o' | 'a';
export interface Cell { ch: string; big: boolean; col: Col; inv: boolean }
export interface Style { big?: boolean; col?: Col; inv?: boolean }
const blank = (): Cell => ({ ch: ' ', big: false, col: 'w', inv: false });

export class Grid {
  public readonly rows: Cell[][] = [];
  constructor() { for (let r = 0; r < ROWS; r++) { const a: Cell[] = []; for (let c = 0; c < COLS; c++) { a.push(blank()); } this.rows.push(a); } }
  public clear(from = 1, to = ROWS): void {
    for (let r = from; r <= to; r++) { for (let c = 0; c < COLS; c++) { const x = this.rows[r - 1][c]; x.ch = ' '; x.big = false; x.col = 'w'; x.inv = false; } }
  }
  /** write text at line (1-9), column (1-24); characters beyond col 24 are dropped */
  public put(line: number, col: number, text: string, st: Style = {}): void {
    if (line < 1 || line > ROWS) { return; }
    const row = this.rows[line - 1];
    for (let i = 0; i < text.length; i++) {
      const c = col - 1 + i; if (c < 0 || c >= COLS) { continue; }
      const x = row[c]; x.ch = text[i]; x.big = !!st.big; x.col = st.col || 'w'; x.inv = !!st.inv;
    }
  }
  /** right-justified so the last character is in column `end` (default 24) */
  public putR(line: number, text: string, st: Style = {}, end = COLS): void { this.put(line, end - text.length + 1, text, st); }
  /** title on line 1 (large, white) with the page number n/m right-justified (small) */
  public title(text: string, page?: string, startCol?: number): void {
    const pg = page || '';
    let start = startCol !== undefined ? startCol : Math.floor((COLS - text.length) / 2) + 1;
    while (pg && start > 1 && start + text.length - 1 > COLS - pg.length - 1) { start--; }
    this.put(1, start, text, { big: true });
    if (pg) { this.putR(1, pg); }
  }
  public toText(withStyle = false): string {
    const out: string[] = [];
    for (let r = 0; r < ROWS; r++) {
      let s = '';
      for (const c of this.rows[r]) { s += c.ch === '0' ? 'Ø' : c.ch; }
      let st = '';
      if (withStyle) { for (const c of this.rows[r]) { st += c.ch === ' ' ? ' ' : (c.inv ? '#' : c.big ? c.col.toUpperCase() : c.col); } }
      out.push(`${r + 1} |${s}|` + (withStyle ? `  ${st}` : ''));
    }
    return out.join('\n');
  }
  /** stable key for change detection */
  public key(): string {
    let s = '';
    for (const row of this.rows) { for (const c of row) { s += c.ch + (c.big ? 'B' : 'b') + c.col + (c.inv ? 'I' : 'i'); } }
    return s;
  }
}

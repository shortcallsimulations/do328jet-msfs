// DO328JET EFB - iPad-style on-screen keyboard (letters / numbers layers, shift, delete, return, dismiss).  The VCockpit view gets no
// keyboard focus, so every text field in the EFB types through this.
import { ICON } from './icons';
import { el, onTap, svg } from './ui';

export interface KbTarget { key(k: string): void; back(): void; enter(): void; hide(): void }
const LET = [['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p', '#BS'], ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l', '#RET'],
  ['#SH', 'z', 'x', 'c', 'v', 'b', 'n', 'm', ',', '.', '#SH'], ['#NUM', '#SP', '#NUM', '#HIDE']];
const NUM = [['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '#BS'], ['-', '/', ':', ';', '(', ')', '$', '&', '@', '#RET'],
  ['#SH', '_', '.', ',', '?', '!', '\'', '"', '+', '=', '#SH'], ['#ABC', '#SP', '#ABC', '#HIDE']];

export class Keyboard {
  private box: HTMLElement; private t: KbTarget | null = null; private layer: 'let' | 'num' = 'let'; private shift = false;
  constructor(parent: HTMLElement) { this.box = el('div', 'kb', parent); this.draw(); }
  public visible(): boolean { return this.box.classList.contains('on'); }
  public show(t: KbTarget): void { this.t = t; this.layer = 'let'; this.shift = false; this.draw(); this.box.classList.add('on'); }
  public hide(): void { const t = this.t; this.box.classList.remove('on'); this.t = null; if (t) { t.hide(); } }
  private draw(): void {
    this.box.innerHTML = '';
    const rows = this.layer === 'let' ? LET : NUM;
    rows.forEach((r, ri) => {
      const row = el('div', 'kb-row r' + ri, this.box);
      for (const k of r) {
        const sp = k[0] === '#' && k.length > 1;
        const key = el('div', 'kb-k' + (sp ? ' sp ' + k.substring(1).toLowerCase() : ''), row);
        if (!sp) { key.textContent = this.layer === 'let' && this.shift ? k.toUpperCase() : k; }
        else if (k === '#BS') { key.appendChild(svg(ICON.backspace)); }
        else if (k === '#SH') { key.appendChild(svg(ICON.shift)); if (this.shift) { key.classList.add('lit'); } }
        else if (k === '#HIDE') { key.appendChild(svg(ICON.kbdown)); }
        else { key.textContent = k === '#RET' ? 'return' : k === '#SP' ? 'space' : k === '#NUM' ? '.?123' : 'ABC'; }
        onTap(key, () => this.press(k));
      }
    });
  }
  private press(k: string): void {
    const t = this.t; if (!t) { return; }
    if (k === '#BS') { t.back(); return; }
    if (k === '#RET') { t.enter(); return; }
    if (k === '#HIDE') { this.hide(); return; }
    if (k === '#SH') { this.shift = !this.shift; this.draw(); return; }
    if (k === '#NUM') { this.layer = 'num'; this.draw(); return; }
    if (k === '#ABC') { this.layer = 'let'; this.draw(); return; }
    if (k === '#SP') { t.key(' '); return; }
    t.key(this.layer === 'let' && this.shift ? k.toUpperCase() : k);
    if (this.shift) { this.shift = false; this.draw(); }
  }
}

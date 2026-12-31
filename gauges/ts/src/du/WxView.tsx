/// <reference types="@microsoft/msfs-types/js/netbingmap" />
/// <reference types="@microsoft/msfs-types/js/common" />
/// <reference types="@microsoft/msfs-types/js/types" />
// DO328JET - weather radar / ground map / EGPWS terrain picture for the MFDs and the PFD arc + WX format (traffic + weather build,
// 2026-10-09).  One msfs-sdk BingComponent per display (the sim's Bing map + weather radar renderer) in a div UNDER the display's SVG
// (DuBase.underlay); the SVG draws the masks, range rings and annunciations over it.
//   WX    weather radar: EWeatherRadar.HORIZONTAL (the sim draws the precipitation in a cone ahead of the aircraft, heading up, centred on
//         the aircraft image; as the sdk MapBingLayer), cone = the radar sector (120 / 60 deg), colours = WxDefs.wxLevels (TMJ 34 table),
//         terrain black.
//   GMAP  ground map: the same plus the terrain coloured by elevation (WxDefs.gmapColor - APPROXIMATE, no ground returns in the sim);
//         the SVG masks it to the sector.
//   TERR  EGPWS terrain: no weather, EBingReference.PLANE (terrain heights relative to the aircraft) with the Fig. 83 bands
//         (WxDefs.egpwsColor), north-up image rotated heading-up here (as MapBingLayer).
// v1.54 (the author: "are we using the latest (working titles) weather radar?" / "we can get the tilt working"): antenna tilt = the sim's
// radar pitch offset (Coherent SET_MAP_WEATHER_RADAR_PBH, as the sim's own newer msfs-sdk BingComponent.setWeatherRadarPbhOffset -
// not in the public sdk source we build with; found 2026-11-12 in the sim's WTG3000v2 msfssdk.js), stabilised in pitch and bank
// (SET_MAP_WEATHER_RADAR_STABILIZATION - P-660 stabilisation on, INFERRED); re-sent after every wake / re-bind.  An older sim without
// these calls just rejects them (no change to the picture).
// The picture is positioned in display pixels: aircraft at (cx, cy), full range = r px.
import { ArraySubject, BingComponent, FSComponent, Subject, Vec2Subject, WxrMode } from '@microsoft/msfs-sdk';
import { H, W } from './DuKit';
import { egpwsColor, gmapColor, wxLevels } from '../shared/WxDefs';

// the Bing enums live in the sim's /JS/NetBingMap.js (msfs-types js/netbingmap.d.ts); defined here with the same values if a page did not
// load it (defensive - the sdk BingComponent reads them at bind time)
{
  const w = window as unknown as Record<string, unknown>;
  if (typeof w.EBingMode === 'undefined') { w.EBingMode = { CURSOR: 'Cursor', PLANE: 'Plane', VFR: 'Vfr', HORIZON: 'Horizon', TOPVIEW: 'Topview' }; }
  if (typeof w.EBingReference === 'undefined') { w.EBingReference = { SEA: 'Sea', PLANE: 'Plane', AERIAL: 'Aerial' }; }
  if (typeof w.EWeatherRadar === 'undefined') { w.EWeatherRadar = { OFF: 'Off', TOPVIEW: 'Topview', HORIZONTAL: 'Horizontal', VERTICAL: 'Vertical' }; }
  if (typeof w.BingMapsFlags === 'undefined') { w.BingMapsFlags = { FL_BINGMAP_REF_PLANE: 1, FL_BINGMAP_REF_AERIAL: 2, FL_BINGMAP_3D: 4, FL_BINGMAP_3D_TOPVIEW: 8 }; }
}
export type WxPic = 'OFF' | 'WX' | 'GMAP' | 'TERR';
export interface WxPicState {
  pic: WxPic; cx: number; cy: number; r: number; rangeNm: number; lat: number; lon: number; hdgTrue: number;
  sectorDeg: number; gain: number; gearDown: boolean; terrAlert: number;
  /** v1.54: antenna tilt, deg, + up (L:DO328_WX<n>_TILT) */
  tilt: number;
}
const STEPS = 61;
const hex = (c: string): number => BingComponent.hexaToRGBColor(c);

export class WxView {
  private readonly wrap: HTMLDivElement;
  private bing: BingComponent | null = null;
  private readonly wxr = Subject.create<WxrMode>({ mode: EWeatherRadar.OFF, arcRadians: 0.5 });
  private readonly earth = ArraySubject.create<number>(new Array(STEPS + 1).fill(0));
  private readonly elevRange = Vec2Subject.create(new Float64Array([0, 30000]));
  private readonly ref = Subject.create<EBingReference>(EBingReference.SEA);
  private readonly wxColors = ArraySubject.create<readonly [number, number]>(wxLevels(0).map(([c, r]) => [BingComponent.hexaToRGBAColor(c), r] as const));
  private readonly res = Vec2Subject.create(new Float64Array([512, 512]));
  private key = ''; private colKey = ''; private wxKey = ''; private lastPos = 0; private awake = false;
  private size = 0; private resN = 0;
  private pbhKey = ''; private epoch = 0;
  /** v0.34: EGPWS dot screen over the terrain picture (black with ~2 px holes on a jittered 3 px grid, ~33 % open - Honeywell terrain picture) - drawn once */
  private readonly dots: HTMLCanvasElement | null = null;

  constructor(parent: HTMLElement, private readonly id: string) {
    this.wrap = document.createElement('div');
    const s = this.wrap.style; s.position = 'absolute'; s.left = '0'; s.top = '0'; s.width = '10px'; s.height = '10px'; s.display = 'none';
    s.transformOrigin = '50% 50%';
    parent.appendChild(this.wrap);
    try {
      const c = document.createElement('canvas'); c.width = W; c.height = H;
      const cs = c.style; cs.position = 'absolute'; cs.left = '0'; cs.top = '0'; cs.width = `${W}px`; cs.height = `${H}px`; cs.display = 'none';
      const x = c.getContext('2d');
      if (x) {
        x.fillStyle = '#000'; x.fillRect(0, 0, W, H);
        let seed = 328;
        const rnd = (): number => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
        for (let y = 0; y < H; y += 3) { for (let xx = 0; xx < W; xx += 3) { if (rnd() < 0.75) { x.clearRect(xx + Math.floor(rnd() * 2), y + Math.floor(rnd() * 2), 2, 2); } } }
        parent.appendChild(c); this.dots = c;
      }
    } catch (e) { this.dots = null; }
    try {
      const ref = FSComponent.createRef<BingComponent>();
      const node = (
        <BingComponent ref={ref} id={id} mode={EBingMode.PLANE} resolution={this.res}
          earthColors={this.earth} earthColorsElevationRange={this.elevRange} reference={this.ref} wxrMode={this.wxr} wxrColors={this.wxColors} delay={500} />
      );
      FSComponent.render(node, this.wrap);
      this.bing = ref.getOrDefault();
    } catch (e) { console.error('[DO328 WX] bing', e); this.bing = null; }
  }

  public update(now: number, st: WxPicState): void {
    const b = this.bing;
    const on = st.pic !== 'OFF' && !!b;
    if (!on) {
      if (this.awake && b) { b.sleep(); this.awake = false; }
      this.wrap.style.display = 'none'; this.key = ''; if (this.dots) { this.dots.style.display = 'none'; } return;
    }
    if (!this.awake && b) { b.wake(); this.awake = true; this.epoch++; }
    const bb = b as BingComponent;
    // geometry: square 2r centred on the aircraft
    const size = Math.round(2 * st.r);
    const rs = st.pic === 'TERR' ? Math.max(64, Math.round(size / 3)) : Math.min(1024, size);   // v0.34: terrain at a third of the pixels
    if (size !== this.size || rs !== this.resN) { this.size = size; this.resN = rs; this.res.set(rs, rs); }
    if (this.dots) { const d = st.pic === 'TERR' && st.terrAlert < 2 ? 'block' : 'none'; if (this.dots.style.display !== d) { this.dots.style.display = d; } }
    const s = this.wrap.style; s.display = 'block';
    s.visibility = bb.isBound() ? 'visible' : 'hidden';                 // no empty / broken image before the sim binds the Bing instance
    const k = `${st.pic}|${Math.round(st.cx)}|${Math.round(st.cy)}|${size}`;
    if (k !== this.key) {
      this.key = k;
      s.left = `${Math.round(st.cx - size / 2)}px`; s.top = `${Math.round(st.cy - size / 2)}px`; s.width = `${size}px`; s.height = `${size}px`;
    }
    // TERR: north-up image turned heading-up; WX / GMAP: the sim draws heading-up already
    s.transform = st.pic === 'TERR' ? `rotate(${(-st.hdgTrue).toFixed(1)}deg)` : 'none';
    // mode
    const wk = `${st.pic}|${st.sectorDeg}`;
    if (wk !== this.wxKey) {
      this.wxKey = wk;
      this.ref.set(st.pic === 'TERR' ? EBingReference.PLANE : EBingReference.SEA);
      this.wxr.set({ mode: st.pic === 'TERR' ? EWeatherRadar.OFF : EWeatherRadar.HORIZONTAL, arcRadians: st.sectorDeg * Math.PI / 180 });
    }
    // v1.54: antenna tilt (pitch offset) + stabilisation, only once the sim has bound the Bing instance (uid known)
    if (st.pic !== 'TERR' && bb.isBound()) {
      const uid = (bb as unknown as { uid: number }).uid, tilt = Math.max(-15, Math.min(15, st.tilt || 0));
      const pk = `${uid}|${this.epoch}|${this.wxKey}|${tilt.toFixed(1)}|${Math.floor(now / 10000)}`;   // + mode change, + every 10 s (belt and braces)
      if (uid >= 0 && pk !== this.pbhKey) {
        this.pbhKey = pk;
        const co = (window as unknown as { Coherent?: { call: (...a: unknown[]) => unknown } }).Coherent;
        const call = (...a: unknown[]): void => {
          try { const r = co && co.call(...a) as Promise<unknown> | undefined; if (r && typeof r.catch === 'function') { r.catch(() => undefined); } } catch (e) { /* older sim */ }
        };
        call('SET_MAP_WEATHER_RADAR_STABILIZATION', uid, true, true);
        // sim sdk: setWeatherRadarPbhOffset(pitch +DOWN, ...) sends -pitch -> for a tilt + UP the value sent is +tilt (rad)
        call('SET_MAP_WEATHER_RADAR_PBH', uid, tilt * Math.PI / 180, 0, 0);
      }
    } else if (st.pic === 'TERR') { this.pbhKey = ''; }
    // colours
    const ck = `${st.pic}|${st.gain}|${st.gearDown ? 1 : 0}|${st.terrAlert}`;
    if (ck !== this.colKey) {
      this.colKey = ck;
      const e: number[] = [];
      if (st.pic === 'TERR') {
        this.elevRange.set(-3000, 3000); e.push(hex('#000000'));
        // v0.34 (route test KMTJ, the author: 'as I climbed away the ground got more red'): with the PLANE reference the sim indexes the colours
        // by CLEARANCE (aircraft altitude - terrain), not terrain - aircraft - so the table runs from 3000 ft above the aircraft to 3000 below
        for (let i = 0; i < STEPS; i++) { e.push(hex(egpwsColor(3000 - i * 6000 / (STEPS - 1), st.gearDown, st.terrAlert))); }
      } else if (st.pic === 'GMAP') {
        this.elevRange.set(0, 12000); e.push(hex('#000000'));
        for (let i = 0; i < STEPS; i++) { e.push(hex(gmapColor(i * 12000 / (STEPS - 1)))); }
      } else {
        this.elevRange.set(0, 30000); for (let i = 0; i <= STEPS; i++) { e.push(0); }
      }
      this.earth.set(e);
      this.wxColors.set(wxLevels(st.gain).map(([c, r]) => [BingComponent.hexaToRGBAColor(c), r] as const));
    }
    // position / radius at 5 Hz
    if (now - this.lastPos > 200) {
      this.lastPos = now;
      try { bb.setPositionRadius(new LatLong(st.lat, st.lon), Math.max(500, st.rangeNm * 1852)); } catch (e) { /* not bound yet */ }
    }
  }
}

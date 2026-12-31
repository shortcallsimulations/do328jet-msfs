// DO328JET overhead PRESSURIZATION panel - LAND ELEV window (5-digit LCD, FCOM 'Pressurization Control Panel').
// Plain JS VCockpit instrument (as DcVolt.js): segments are DOM elements.  L:DO328_AIR_ELEV_DISP (AirLogic.ts): 0 blank (manual mode /
// no power), 1 value L:DO328_AIR_LAND_ELEV ft, 2 dashes (no landing elevation set), 3 '88888' (10 s power-up test), 4 BITE fault code ' A0nn' (v0.50: nn = L:DO328_AIR_ELEV_CODE, T-AC Fig. 45 / 48).

// v0.22b: automatic brightness (as shared/Daylight.ts photocell): the material carries the day maximum (emissive 40), night = 0.1
function do328Photocell() {
  var g = function (n, u) { var v = SimVar.GetSimVarValue(n, u); return (typeof v === 'number' && isFinite(v)) ? v : 0; };
  var doy = g('E:ZULU DAY OF YEAR', 'number') || 172, utcH = g('E:ZULU TIME', 'seconds') / 3600;
  var lat = g('PLANE LATITUDE', 'degree latitude') * Math.PI / 180, lon = g('PLANE LONGITUDE', 'degree longitude');
  var gm = 2 * Math.PI / 365 * (doy - 1 + (utcH - 12) / 24);
  var decl = 0.006918 - 0.399912 * Math.cos(gm) + 0.070257 * Math.sin(gm) - 0.006758 * Math.cos(2 * gm) + 0.000907 * Math.sin(2 * gm) - 0.002697 * Math.cos(3 * gm) + 0.00148 * Math.sin(3 * gm);
  var eot = 229.18 * (0.000075 + 0.001868 * Math.cos(gm) - 0.032077 * Math.sin(gm) - 0.014615 * Math.cos(2 * gm) - 0.040849 * Math.sin(2 * gm));
  var ha = ((utcH * 60 + eot + 4 * lon) / 4 - 180) * Math.PI / 180;
  var el = Math.asin(Math.max(-1, Math.min(1, Math.sin(lat) * Math.sin(decl) + Math.cos(lat) * Math.cos(decl) * Math.cos(ha)))) * 180 / Math.PI;
  var t = Math.max(0, Math.min(1, (el + 6) / 14)); t = t * t * (3 - 2 * t);
  return 0.1 + 0.9 * t;
}

var LE_SEG = { '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', '-': 'g', ' ': '', 'A': 'abcefg' };
var LE_ON = '#e2ebe4', LE_OFF = 'rgba(220,235,225,0.05)';
class Do328LandElev extends BaseInstrument {
  get templateID() { return 'Do328LandElev'; }
  get isInteractive() { return false; }
  isElectricityAvailable() { return true; }
  connectedCallback() {
    super.connectedCallback(); this.last = 0; this.shown = null; this.digits = [];
    var root = this.querySelector('#ElevRoot') || document.getElementById('ElevRoot');
    for (var i = 0; i < 5; i++) { this.digits.push(this.digit(root, 40 + i * 116, 38)); }
  }
  seg(root, x, y, w, h) {
    var d = document.createElement('div');
    d.style.position = 'absolute'; d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px';
    d.style.backgroundColor = LE_OFF; d.style.transform = 'skewX(-6deg)'; root.appendChild(d); return d;
  }
  digit(root, x, y) {
    var w = 84, h = 180, t = 16, S = {};
    S.a = this.seg(root, x + t, y, w - 2 * t, t); S.b = this.seg(root, x + w - t, y + t, t, h / 2 - 1.5 * t);
    S.c = this.seg(root, x + w - t, y + h / 2 + t / 2, t, h / 2 - 1.5 * t); S.d = this.seg(root, x + t, y + h - t, w - 2 * t, t);
    S.e = this.seg(root, x, y + h / 2 + t / 2, t, h / 2 - 1.5 * t); S.f = this.seg(root, x, y + t, t, h / 2 - 1.5 * t);
    S.g = this.seg(root, x + t, y + h / 2 - t / 2, w - 2 * t, t);
    return S;
  }
  Update() {
    super.Update();
    var now = Date.now(); if (now - this.last < 150) { return; } this.last = now;
    if (!(now - (this.pcT || 0) < 2000)) { this.pcT = now; var pr = this.querySelector('#ElevRoot') || document.getElementById('ElevRoot'); if (pr) { pr.style.opacity = do328Photocell().toFixed(3); } }
    var mode = 0, v = 0, code = 0;
    try { mode = Math.round(SimVar.GetSimVarValue('L:DO328_AIR_ELEV_DISP', 'number') || 0); v = SimVar.GetSimVarValue('L:DO328_AIR_LAND_ELEV', 'number') || 0; code = Math.round(SimVar.GetSimVarValue('L:DO328_AIR_ELEV_CODE', 'number') || 0); } catch (e) { }
    var s = mode === 4 ? ' A0' + (code < 10 ? '0' : '') + String(code % 100) : mode === 3 ? '88888' : mode === 2 ? '-----' : mode === 1 ? String(Math.round(v)) : '';
    if (s.length > 5) { s = s.slice(-5); }
    while (s.length < 5 && mode === 1) { s = ' ' + s; }
    if (s === this.shown) { return; } this.shown = s;
    for (var i = 0; i < 5; i++) {
      var ch = s ? s.charAt(i) : null, on = ch === null ? null : (LE_SEG[ch] || '');
      for (var k in this.digits[i]) { this.digits[i][k].style.backgroundColor = on === null ? 'transparent' : (on.indexOf(k) >= 0 ? LE_ON : LE_OFF); }
    }
  }
}
registerInstrument('do328-landelev', Do328LandElev);

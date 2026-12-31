// DO328JET overhead ELECTRIC panel - DC voltmeters 21PX (MAIN BUS 1, left half) / 20PX (MAIN BUS 2, right half).
// Plain JS VCockpit instrument (no SDK): green 7-segment readout "27.5" from L:DO328_ELEC_DCV_1/2 (written by the systems host,
// 0 when the meter has no power -> display dark).  Both windows share one 640 x 128 texture ($OH_DCV, build_overhead.py UVs).
// v2: segments are DOM elements (v1 drew on a <canvas>, which froze on its first frame in the sim - the author: stuck at 25.7 V).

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

var DCV_SEG = { '0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', ' ': '' };
var DCV_ON = '#5dff7a', DCV_OFF = 'rgba(70,255,120,0.06)';
class Do328DcVolt extends BaseInstrument {
  get templateID() { return 'Do328DcVolt'; }
  get isInteractive() { return false; }
  isElectricityAvailable() { return true; }          // power comes from the meter's own L:var (0 = dark)
  connectedCallback() {
    super.connectedCallback(); this.last = 0; this.meters = [];
    var root = this.querySelector('#DcvRoot') || document.getElementById('DcvRoot');
    for (var m = 0; m < 2; m++) {
      var x0 = m * 320, X = [x0 + 34, x0 + 120, x0 + 222], digits = [];
      for (var i = 0; i < 3; i++) { digits.push(this.digit(root, X[i], 14)); }
      var dp = this.seg(root, x0 + 200, 102, 12, 12);
      this.meters.push({ digits: digits, dp: dp, shown: null });
    }
  }
  seg(root, x, y, w, h) {
    var d = document.createElement('div');
    d.style.position = 'absolute'; d.style.left = x + 'px'; d.style.top = y + 'px'; d.style.width = w + 'px'; d.style.height = h + 'px';
    d.style.backgroundColor = DCV_OFF; root.appendChild(d); return d;
  }
  digit(root, x, y) {
    var w = 70, h = 100, t = 12, S = {};
    S.a = this.seg(root, x + t, y, w - 2 * t, t); S.b = this.seg(root, x + w - t, y + t, t, h / 2 - 1.5 * t);
    S.c = this.seg(root, x + w - t, y + h / 2 + t / 2, t, h / 2 - 1.5 * t); S.d = this.seg(root, x + t, y + h - t, w - 2 * t, t);
    S.e = this.seg(root, x, y + h / 2 + t / 2, t, h / 2 - 1.5 * t); S.f = this.seg(root, x, y + t, t, h / 2 - 1.5 * t);
    S.g = this.seg(root, x + t, y + h / 2 - t / 2, w - 2 * t, t);
    return S;
  }
  Update() {
    super.Update();
    var now = Date.now(); if (now - this.last < 200) { return; } this.last = now;
    if (!(now - (this.pcT || 0) < 2000)) { this.pcT = now; var pr = this.querySelector('#DcvRoot') || document.getElementById('DcvRoot'); if (pr) { pr.style.opacity = do328Photocell().toFixed(3); } }
    var v = [0, 0];
    try { v[0] = SimVar.GetSimVarValue('L:DO328_ELEC_DCV_1', 'number') || 0; v[1] = SimVar.GetSimVarValue('L:DO328_ELEC_DCV_2', 'number') || 0; } catch (e) { }
    for (var m = 0; m < 2; m++) { this.show(this.meters[m], v[m]); }
  }
  show(M, v) {
    var s = v < 0.5 ? '' : Math.min(99.9, v).toFixed(1);       // unpowered: dark window (no ghost segments)
    if (s === M.shown) { return; } M.shown = s;
    if (s.length === 3) { s = ' ' + s; }                         // " 9.5"
    var d = s ? [s.charAt(0), s.charAt(1), s.charAt(3)] : null;
    for (var i = 0; i < 3; i++) {
      var on = d ? (DCV_SEG[d[i]] || '') : null;
      for (var k in M.digits[i]) { M.digits[i][k].style.backgroundColor = on === null ? 'transparent' : (on.indexOf(k) >= 0 ? DCV_ON : DCV_OFF); }
    }
    M.dp.style.backgroundColor = d ? DCV_ON : 'transparent';
  }
}
registerInstrument('do328-dcvolt', Do328DcVolt);

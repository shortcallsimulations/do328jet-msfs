// DO328 diagnostic instrument: plain hand-written JS, no bundler / SDK. Shows that VCockpit JS instruments load on the EFB screen,
// and reads the systems host heartbeat + two bus voltages.
class Do328Hello extends BaseInstrument {
  get templateID() { return 'Do328Hello'; }
  get isInteractive() { return true; }
  isElectricityAvailable() { return true; }
  connectedCallback() { super.connectedCallback(); this.n = 0; this.t0 = Date.now(); }
  Update() {
    super.Update();
    this.n++;
    if (this.n % 20 !== 0) { return; }
    var el = document.getElementById('HelloInfo');
    if (!el) { return; }
    var g = function (n, u) { try { return SimVar.GetSimVarValue(n, u); } catch (e) { return 'ERR ' + e; } };
    el.innerHTML = 'Update() running: ' + this.n + ' frames, ' + ((Date.now() - this.t0) / 1000).toFixed(0) + ' s' +
      '<br/>systems host heartbeat: ' + g('L:DO328_ELEC_HOST_ALIVE', 'number') +
      '<br/>MAIN BUS 1: ' + g('ELECTRICAL BUS VOLTAGE:4', 'volts') + ' V' +
      '<br/>HOT BUS 1: ' + g('ELECTRICAL BUS VOLTAGE:1', 'volts') + ' V' +
      '<br/>BAT 1 pb: ' + g('L:DO328_OH_BAT_1', 'number') +
      '<br/>line 4 (BAT RLY 1): ' + g('LINE CONNECTION ON:4', 'bool');
  }
}
registerInstrument('do328-hello', Do328Hello);

// EFB preview only (v0.55 Performance app): stands in for the FMS gauge's runway service (fms/core/PerfRwys.ts) with fixture airports,
// and sets the sim weather / weight.  Loaded with ?perf=1.
(function () {
  const APT = {
    EKCH: { name: 'Copenhagen Kastrup', elevFt: 17, rwys: [
      { id: '04L', crsT: 41.6, lenM: 3600, ldaM: 3600, elevFt: 17, slope: 0 }, { id: '04R', crsT: 41.6, lenM: 3300, ldaM: 3300, elevFt: 12, slope: 0 },
      { id: '12', crsT: 124.5, lenM: 2800, ldaM: 2800, elevFt: 16, slope: 0 }, { id: '22L', crsT: 221.6, lenM: 3300, ldaM: 3300, elevFt: 13, slope: 0 },
      { id: '22R', crsT: 221.6, lenM: 3600, ldaM: 3600, elevFt: 16, slope: 0, ils: '109.90' }, { id: '30', crsT: 304.5, lenM: 2800, ldaM: 2800, elevFt: 17, slope: 0 }] },
    EDDH: { name: 'Hamburg', elevFt: 53, rwys: [
      { id: '05', crsT: 53.5, lenM: 3250, ldaM: 3250, elevFt: 49, slope: 0 }, { id: '15', crsT: 154.0, lenM: 3666, ldaM: 3666, elevFt: 51, slope: 0 },
      { id: '23', crsT: 233.5, lenM: 3250, ldaM: 3250, elevFt: 53, slope: 0, ils: '110.50' }, { id: '33', crsT: 334.0, lenM: 3666, ldaM: 3666, elevFt: 52, slope: 0 }] },
    LOWI: { name: 'Innsbruck', elevFt: 1906, rwys: [
      { id: '08', crsT: 79.5, lenM: 2000, ldaM: 2000, elevFt: 1906, slope: 0.1 }, { id: '26', crsT: 259.5, lenM: 2000, ldaM: 2000, elevFt: 1900, slope: -0.1 }] },
  };
  const set = window.SetStoredData;
  window.SetStoredData = (k, v) => {
    set(k, v);
    if (k !== 'DO328_PERF_RWYREQ') { return; }
    const i = String(v).indexOf('|'), seq = parseFloat(String(v).substring(0, i)); let id = String(v).substring(i + 1);
    if (id === '*') { id = 'EKCH'; }
    const a = APT[id];
    setTimeout(() => set('DO328_PERF_RWYS', JSON.stringify(a ? { seq, ident: id, name: a.name, elevFt: a.elevFt, rwys: a.rwys } : { seq, ident: id, name: '', elevFt: 0, rwys: [], err: 'NOT FOUND' })), 300);
  };
  const V = { 'SIM ON GROUND': 1, 'TOTAL WEIGHT': 30500, 'AMBIENT WIND DIRECTION': 230, 'AMBIENT WIND VELOCITY': 11, 'AMBIENT TEMPERATURE': 13, 'SEA LEVEL PRESSURE': 1018 };
  for (const k in V) { window.SimVar.SetSimVarValue(k, 'number', V[k]); }
})();

// helper for perf_shoot.py: the model's numbers for the preview fixture (node)
import { landing, takeoff } from '../../ts/src/shared/Told';
const to = takeoff(30500 - 198, 12, { elevFt: 16, qnhHpa: 1018, oatC: 13, windFromT: 230, windKt: 11, crsT: 221.6, lenM: 3600, slopePct: 0, wet: false });
const to30 = takeoff(30500 - 198, 12, { elevFt: 17, qnhHpa: 1018, oatC: 13, windFromT: 230, windKt: 11, crsT: 304.5, lenM: 2800, slopePct: 0, wet: false });
const ld = landing(28417, 32, { elevFt: 53, qnhHpa: 1019, oatC: 15, windFromT: 240, windKt: 9, gustKt: 0, crsT: 233.5, lenM: 3250, slopePct: 0, wet: false });
console.log(JSON.stringify({ to: [to.v1, to.vr, to.v2, to.vsec, to.n1, to.reqM], to30: [to30.v1, to30.vr, to30.v2, to30.vsec], ld: [ld.vref, ld.vapp, ld.n1, ld.reqM] }));

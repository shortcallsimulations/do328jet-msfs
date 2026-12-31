// v0.90 APPROACH list order bench (the author 2026-10-20, KCAE: 'when selecting an approach the precision approach (ILS) should be on top').
// FMZ-2000 POM fig 4-54 (runways in order: ILS 04, 12L, 12R, 22, 30L, 30R) and fig 6-106 (ILS 30L above NDB 30L).  Run from sys/test:
//   node fms_build.mjs fms_appr_order_bench.ts fms_appr_order_bench.js && node fms_appr_order_bench.js
import './sim_shim';
import { ApproachProcedure } from '@microsoft/msfs-sdk';
import { apprOrder, apprRwy, apprType } from '../ts/src/fms/cdu/pages/Proc';
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const A = (type: number, rwy: number, des = 0, suffix = ''): ApproachProcedure =>
  ({ approachType: type, runwayNumber: rwy, runwayDesignator: des, approachSuffix: suffix, transitions: [], finalLegs: [], missedLegs: [] } as unknown as ApproachProcedure);
const order = (l: ApproachProcedure[]): string[] => l.map((a, i) => ({ a, i })).sort((p, q) => apprOrder(p.a, p.i, q.a, q.i)).map(o => `${apprType(o.a)} ${apprRwy(o.a)}`);
// KCAE runway 11 as the sim's data base listed it (screenshot): LOC 11, RNAV 11, ILS 11
const kcae = order([A(5, 11), A(10, 11), A(4, 11)]);
console.log('     KCAE 11:', kcae.join(' / '));
check(kcae[0] === 'ILS 11' && kcae[1] === 'RNAV 11' && kcae[2] === 'LOC 11', 'KCAE 11: ILS on top, then RNAV (the author: RNAV above LOC), then LOC');
// fig 6-106: NDB 30L listed before ILS 30L in the data base -> ILS first
const f106 = order([A(3, 30, 1), A(4, 30, 1)]);
check(f106[0] === 'ILS 30L' && f106[1] === 'NDB 30L', 'fig 6-106: ILS 30L above NDB 30L');
// fig 4-54: runways ascending, L before R
const f54 = order([A(4, 30, 2), A(4, 22), A(4, 12, 2), A(4, 30, 1), A(4, 4), A(4, 12, 1)]);
console.log('     KMSP:', f54.join(' / '));
check(f54.join(',') === 'ILS 04,ILS 12L,ILS 12R,ILS 22,ILS 30L,ILS 30R', 'fig 4-54: ILS 04, 12L, 12R, 22, 30L, 30R');
// mixed airport: per runway precision first; circling (no runway) last; same type keeps the suffix order
const mix = order([A(1, 0, 0, 'A'), A(10, 23, 0, 'Z'), A(2, 5), A(4, 23), A(10, 23, 0, 'Y'), A(9, 5), A(5, 5)]);
console.log('     mixed:', mix.join(' / '));
check(mix[0].startsWith('LOC') && mix[1].startsWith('VOR') && mix[2].startsWith('NDBDME') && mix[3].startsWith('ILS') &&
  mix[4] === 'RNAV-Y 23' && mix[5] === 'RNAV-Z 23' && mix[6].startsWith('GPS-A'), 'mixed: runway order, precision first, suffix order, circling last');
const r23 = order([A(5, 23), A(3, 23), A(10, 23), A(4, 23), A(2, 23)]);
console.log('     rwy 23:', r23.join(' / '));
check(r23.join(',') === 'ILS 23,RNAV 23,LOC 23,VOR 23,NDB 23', 'one runway: ILS, RNAV, LOC, VOR, NDB');
console.log(fails ? `${fails} FAILED` : 'ALL PASS'); if (fails) { process.exit(1); }

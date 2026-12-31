// EFB preview only: runs the systems host's failure scheduler (FailLogic) in the browser harness against the stubbed SimVar /
// DataStorage, so the Failures app's armed / random / history pages can be exercised without the sim.  Loaded with ?host=1.
import { FailLogic } from '../../ts/src/systems/FailLogic';
const h = new FailLogic((k, v) => { (window as unknown as { __keys: string[] }).__keys.push(k + ':' + v); });
(window as unknown as { __keys: string[] }).__keys = [];
setInterval(() => { try { h.update(Date.now()); } catch (e) { console.error(e); } }, 100);

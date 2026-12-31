// DU preview only (Chromium): draws PfdPage on its 768 x 876 raster with stubbed SimVars - used to check the v0.47 sensor failure flags.
import { PfdPage } from '../../ts/src/du/PfdPage';
const q = new URLSearchParams(location.search);
const g = document.getElementById('pg') as unknown as SVGGElement;
const page = new PfdPage(g, +(q.get('side') || 1));
setInterval(() => { try { page.update(Date.now(), false); } catch (e) { console.error(e); } }, 100);
(window as unknown as { __ready: boolean }).__ready = true;

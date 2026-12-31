// DO328JET EFB - GSX Pro Couatl Remote API v2 client (v0.49).  Protocol from the GSX Pro manual (pp. 265-291): one WebSocket to
// ws://127.0.0.1:<port> (8744 unless changed in GSX), subscribe to 'state' -> a full snapshot, then patches that replace one top-level
// key; 'event' frames for the engine going up / down and the startup progress; commands are {type:'command', id, verb, args} answered
// by a 'result' with the same id.  Auto-reconnects (2 s, backing off to 15 s while nothing answers).  The sim's Coherent view has a
// WebSocket like any browser; in the preview harness a mock replaces it (sys/test/efb_preview/gsx_mock.js).
import { GsxResult, GsxSnapshot } from '../../shared/Gsx';

export type GsxConn = 'off' | 'connecting' | 'open';
interface Frame { type?: string; path?: string; value?: unknown; topic?: string; gsxRunning?: boolean; restarting?: boolean; model?: unknown;
  id?: string; ok?: boolean; error?: { code: string; message?: string }; payload?: unknown; capabilities?: string[]; [k: string]: unknown }

export class GsxClient {
  public state: GsxSnapshot = {};
  public conn: GsxConn = 'off';
  public gsxRunning = false;
  public restarting = false;
  public caps: string[] = [];
  /** bumps on every change so views can repaint cheaply */
  public rev = 0;
  public lastError = '';
  private ws: WebSocket | null = null;
  private retryAt = 0; private fails = 0; private seq = 0;
  private pending = new Map<string, { resolve: (r: GsxResult) => void; t: number }>();
  private listeners: ((key: string) => void)[] = [];

  /** enabled: the user wants GSX (Options); mayDial: worth dialling now (GSX's engine flag is up, or the Ground app is open) - an open
   *  connection is kept either way, so the console isn't filled with refused connections when GSX isn't running */
  constructor(private readonly port: () => number, private readonly enabled: () => boolean, private readonly mayDial: () => boolean = () => true) {}

  public on(fn: (key: string) => void): void { this.listeners.push(fn); }
  private emit(key: string): void { this.rev++; for (const f of this.listeners) { try { f(key); } catch (e) { /* keep */ } } }

  /** call often (5 Hz): connects / reconnects, times out commands */
  public tick(now = Date.now()): void {
    if (!this.enabled()) { if (this.ws) { this.close(); } return; }
    if (!this.ws && now >= this.retryAt && this.mayDial()) { this.connect(now); }
    this.pending.forEach((p, id) => { if (now - p.t > 8000) { this.pending.delete(id); p.resolve({ ok: false, id, error: { code: 'timeout' } }); } });
  }
  /** retry now (user asked) */
  public kick(): void { this.fails = 0; this.retryAt = 0; if (this.ws && this.conn !== 'open') { this.close(); } }
  public close(): void {
    const w = this.ws; this.ws = null;
    if (w) { try { w.onopen = null; w.onmessage = null; w.onclose = null; w.onerror = null; w.close(); } catch (e) { /* closed */ } }
    this.down('');
  }

  private connect(now: number): void {
    let w: WebSocket;
    this.conn = 'connecting'; this.emit('conn');
    try { w = new WebSocket(`ws://127.0.0.1:${this.port()}`); } catch (e) { this.lastError = String(e); this.down('refused'); this.backoff(now); return; }
    this.ws = w;
    w.onopen = (): void => { this.fails = 0; this.conn = 'open'; this.lastError = ''; this.send({ type: 'subscribe', channels: ['state', 'prompts', 'toasts'] }); this.emit('conn'); };
    w.onmessage = (ev: MessageEvent): void => { this.frame(typeof ev.data === 'string' ? ev.data : String(ev.data)); };
    w.onerror = (): void => { this.lastError = 'connection error'; };
    w.onclose = (): void => { if (this.ws === w) { this.ws = null; this.down(this.conn === 'open' ? 'closed' : 'refused'); this.backoff(Date.now()); } };
  }
  private backoff(now: number): void { this.fails++; this.retryAt = now + Math.min(15000, 2000 * Math.max(1, this.fails)); }
  private down(why: string): void {
    const was = this.conn; this.conn = 'off'; this.gsxRunning = false;
    if (why) { this.lastError = why; }
    this.pending.forEach((p, id) => p.resolve({ ok: false, id, error: { code: 'disconnected' } })); this.pending.clear();
    if (was !== 'off') { this.emit('conn'); }
  }
  private send(o: Record<string, unknown>): boolean {
    if (!this.ws || this.conn !== 'open') { return false; }
    try { this.ws.send(JSON.stringify(o)); return true; } catch (e) { return false; }
  }

  /** frames: hello / snapshot / patch / event / result (manual §6-§11) */
  public frame(txt: string): void {
    let m: Frame; try { m = JSON.parse(txt) as Frame; } catch (e) { return; }
    switch (m.type) {
      case 'hello':
        this.gsxRunning = !!m.gsxRunning; this.caps = Array.isArray(m.capabilities) ? m.capabilities : []; this.emit('hello'); break;
      case 'snapshot': {
        const s: GsxSnapshot = {}; Object.keys(m).forEach(k => { if (k !== 'v' && k !== 'type' && k !== 'ts') { s[k] = m[k]; } });
        this.state = s; this.emit('*'); break;
      }
      case 'patch': {
        const k = String(m.path || '').replace(/^\//, ''); if (!k) { break; }
        if (m.value === null || m.value === undefined) { delete this.state[k]; } else { this.state[k] = m.value; }
        this.emit(k); break;
      }
      case 'event':
        if (m.topic === 'engine') {
          this.gsxRunning = !!m.gsxRunning;
          if (m.restarting) { this.restarting = true; } else if (m.gsxRunning) { this.restarting = false; }
          this.emit('engine');
        } else if (m.topic === 'startup' && m.model) { this.state.startup = m.model as GsxSnapshot['startup']; this.emit('startup'); }
        else if (m.topic === 'menu') { this.emit('menuEvt'); }
        break;
      case 'result': {
        const p = m.id ? this.pending.get(m.id) : undefined;
        if (p && m.id) { this.pending.delete(m.id); p.resolve({ ok: !!m.ok, id: m.id, payload: m.payload, error: m.error }); }
        break;
      }
      default: break;
    }
  }

  /** send a verb; resolves with the server's result (or a local error) */
  public cmd(verb: string, args: Record<string, unknown> = {}): Promise<GsxResult> {
    const id = 'd328-' + (++this.seq);
    return new Promise((resolve) => {
      if (!this.send({ type: 'command', id, verb, args })) { resolve({ ok: false, id, error: { code: 'offline' } }); return; }
      this.pending.set(id, { resolve, t: Date.now() });
    });
  }
}

/** human text for a result error code (manual §11) */
export function gsxError(code: string): string {
  const t: Record<string, string> = {
    gsx_not_running: 'GSX isn’t running yet', not_available: 'Not available right now', disabled: 'That option is greyed out',
    bad_args: 'GSX didn’t accept the request', offline: 'Not connected to GSX', disconnected: 'The connection to GSX dropped',
    timeout: 'GSX didn’t answer', unknown_verb: 'This GSX version doesn’t support that', internal: 'GSX reported an error',
  };
  return t[code] || code;
}

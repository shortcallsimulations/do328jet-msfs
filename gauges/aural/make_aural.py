"""DO328JET aural alerts - builds every WAV the aircraft plays, the sound.xml that plays them and the TypeScript table the systems
host uses (FMS build 3 follow-up 'sounds + EGPWS', 2026-10-09).

  python3 make_aural.py --piper <dir with piper binary> --voice <en-us-libritts-high.onnx> --speaker <n> --out <dir>

Everything here is generated, nothing is recorded or borrowed (the author: no borrowed material in the add-on):
  * FWC tones (TMJ 31 Ind. & Rec. Fig. 31 'Tone Priority Scheme'): triple chime (red messages), single chime (amber messages),
    fire bell (engine fire), pulsing horn (T/O warning), continuous horn (overspeed), C chord (altitude alert), cavalry charge
    (autopilot disconnect), alternating hi / lo (gear warning) - synthesised below (timbres ESTIMATED, no recording to match).
  * the stick-shaker rattle (mechanical, not a tone) and the EGPWS windshear siren - synthesised.
  * the TCAS voice (traffic + weather build): TCAS II version 7.0 messages (FAA 'Introduction to TCAS II Version 7') and the TMJ 34
    13.5.9 test messages, same voice and shaping as the EGPWS voice.
  * the EGPWS voice (Honeywell phrases, TMJ 34 Fig. 81 + Honeywell Mk V / VII pilot's guide 060-4241-000) - text-to-speech with Piper
    (MIT licence, rhasspy/piper release 2023.11.14-2) and its 'en-us-libritts-high' voice (release v0.0.2), trained on LibriTTS
    (openslr.org/60, CC BY 4.0) - credit line in AURAL_CREDITS.txt.  Each word is synthesised on its own and joined with the short
    gaps of the real voice ('TERRAIN, TERRAIN'), then shaped like a cockpit-speaker voice: 250 Hz high-pass, 6 kHz low-pass, +3 dB
    presence at 2.5 kHz, 3:1 compression, levelled.
WAV: 44.1 kHz, 16-bit PCM, mono (MSFS WAV sounds: 16-bit PCM or MS ADPCM).
sound.xml: MSFS WAV sounds (WwiseData="false") in <SimVarSounds>, one per event slot, each started by its own L:var
(LocalVar="DO328_SND_<ID>" with <Range LowerBound="0.5"/>, as the SDK's LocalVar / Range examples); one-shots: Continuous="false",
BreakOnStop="true"; loops: Continuous="true".  The 12 slots the SDK documents
(custom_sound_01-12) carry the most important sounds; the rest use the other custom slot families (custom_warning_cockpit_sound_NN,
custom_warning_headset_sound_NN, custom_instrument_sound_NN, custom_misc_sound_NN - the SDK lists them, the 01-12 range is implied).
The EFB AURAL page plays every sound for a check in the sim.
"""
import argparse, json, os, subprocess, sys, tempfile, wave
import numpy as np
from scipy import signal

SR = 44100

# ----------------------------------------------------------------------------------------------------------------------------- utils
def env_adsr(n, a=0.005, r=0.02):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def t_(d):
    return np.arange(int(d * SR)) / SR

def norm(x, rms_db=-18.0, peak_db=-1.0):
    x = x - np.mean(x)
    r = np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2)) if np.any(np.abs(x) > 1e-4) else 1e-9
    x = x * (10 ** (rms_db / 20) / r)
    p = np.max(np.abs(x)); lim = 10 ** (peak_db / 20)
    if p > lim: x *= lim / p
    return x

def write(path, x):
    y = np.clip(x, -1, 1); y = (y * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())

def seamless(x, period_s):
    """loop body of length period_s from a longer render (taken from the middle, so the cut is in the steady state)"""
    n = int(round(period_s * SR)); s = (len(x) - n) // 2; m = int(0.012 * SR)
    body = x[s:s + n].copy(); w = np.linspace(0, 1, m)
    body[:m] = x[s + n:s + n + m] * (1 - w) + x[s:s + m] * w     # the loop restart continues what follows the end
    return body

# ----------------------------------------------------------------------------------------------------------------------------- tones
def chime(f=880.0, tau=0.38, d=1.0):
    t = t_(d)
    parts = [(1.0, 1.0, 1.0), (2.0, 0.32, 0.7), (3.0, 0.12, 0.5), (4.16, 0.06, 0.35), (5.43, 0.03, 0.3)]
    x = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (tau * td)) for k, a, td in parts)
    return x * env_adsr(len(t), 0.004, 0.05)

def tone_single_chime():
    return norm(np.concatenate([chime(), np.zeros(int(0.1 * SR))]))

def tone_triple_chime():
    out = np.zeros(int(1.45 * SR))
    for i in range(3):
        c = chime(d=0.85); s = int(i * 0.30 * SR); out[s:s + len(c)] += c
    return norm(out)

def tone_fire_bell():
    # electromechanical bell: 16 strikes / s, inharmonic bell partials, 1.0 s seamless loop
    t = t_(3.0); x = np.zeros_like(t); f = 1180.0
    strike = t_(0.25)
    sk = sum(a * np.sin(2 * np.pi * f * k * strike + ph) * np.exp(-strike / dk)
             for k, a, dk, ph in [(1, 1, 0.20, 0), (2.76, 0.55, 0.09, 1.1), (5.40, 0.32, 0.05, 2.0), (8.93, 0.18, 0.03, 0.4)])
    sk *= env_adsr(len(strike), 0.001, 0.01)
    for i in range(int(3.0 * 16)):
        s = int(i * SR / 16); e = min(len(x), s + len(sk)); x[s:e] += sk[:e - s] * (1.0 if i % 2 == 0 else 0.85)
    return norm(seamless(x, 1.0), -16)

def horn(f=440.0, d=1.0):
    t = t_(d)
    x = sum((1 / k ** 0.9) * np.sin(2 * np.pi * f * k * t) for k in range(1, 12))
    b, a = signal.butter(2, [300, 3500], 'bandpass', fs=SR)
    return signal.lfilter(b, a, x)

def tone_pulsing_horn():
    # T/O configuration warning: intermittent horn, 0.25 s on / 0.25 s off (ESTIMATED cadence), 1.0 s loop
    x = horn(d=3.0); t = t_(3.0)
    gate = ((t % 0.5) < 0.25).astype(float)
    gate = signal.lfilter(*signal.butter(1, 60, fs=SR), gate)   # soft edges
    return norm(seamless(x * gate, 1.0), -17)

def tone_cont_horn():
    return norm(seamless(horn(d=3.0), 1.0), -17)

def tone_c_chord():
    t = t_(1.1)
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(523.25, 1.0), (659.25, 0.85), (783.99, 0.8), (1046.5, 0.25)])
    e = np.minimum(1, t / 0.02) * np.where(t < 0.75, 1.0, np.exp(-(t - 0.75) / 0.12))
    return norm(x * e)

def bugle(f, d, a=0.015):
    t = t_(d)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    x = sum((1 / k ** 0.75) * np.sin(k * ph) for k in range(1, 9))
    e = np.minimum(1, t / a) * np.minimum(1, (d - t) / 0.03)
    return x * e

def tone_cavalry():
    # 'cavalry charge' G4 C5 E5 G5 - E5 G5 (TMJ 31 Fig. 31: AUTOPILOT DISCONNECT)
    notes = [(392.0, 0.10), (523.25, 0.10), (659.25, 0.10), (783.99, 0.24), (0, 0.04), (659.25, 0.11), (783.99, 0.42)]
    x = np.concatenate([bugle(f, d) if f else np.zeros(int(d * SR)) for f, d in notes])
    b, a = signal.butter(2, 4500, fs=SR)
    return norm(signal.lfilter(b, a, x))

def tone_hilo():
    # gear warning: alternating hi / lo, 0.25 s each (ESTIMATED 960 / 720 Hz), 0.5 s loop
    t = t_(0.25)
    def beep(f):
        return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(6 * np.pi * f * t)) * env_adsr(len(t), 0.004, 0.006)
    return norm(np.concatenate([beep(960), beep(720)]))

def tone_ws_siren():
    # EGPWS windshear warning siren (Honeywell pilot's guide: 'a siren, then WINDSHEAR x 3'): two wails 700 -> 1500 -> 700 Hz
    t = t_(1.2); f = 1100 + 400 * np.sin(2 * np.pi * t / 0.6 - np.pi / 2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    return norm(x * env_adsr(len(t), 0.01, 0.05), -17)

def snd_shaker():
    # stick shaker: eccentric-mass motor ~24 Hz knocking the column - thumps + filtered rattle, 1.0 s loop
    t = t_(3.0); rng = np.random.default_rng(328)
    ph = 2 * np.pi * 24 * t
    thump = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)
    rat = rng.standard_normal(len(t)) * (0.5 + 0.5 * np.sin(ph)) ** 6
    b, a = signal.butter(2, [120, 1800], 'bandpass', fs=SR)
    x = 0.6 * thump + 1.8 * signal.lfilter(b, a, rat)
    b2, a2 = signal.butter(2, 30, 'highpass', fs=SR)
    return norm(seamless(signal.lfilter(b2, a2, x), 1.0), -16)

# ----------------------------------------------------------------------------------------------------------------------------- voice
class Voice:
    def __init__(self, piper, model, speaker, length=1.08, noise=0.45, noise_w=0.5):
        self.piper, self.model, self.speaker = piper, model, speaker
        self.length, self.noise, self.noise_w = length, noise, noise_w
        self.cache = {}

    def word(self, text):
        if text in self.cache: return self.cache[text]
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, 'w.wav')
            subprocess.run([self.piper, '-m', self.model, '-s', str(self.speaker), '--length_scale', str(self.length),
                            '--noise_scale', str(self.noise), '--noise_w', str(self.noise_w), '-f', out],
                           input=text.encode(), check=True, capture_output=True)
            with wave.open(out) as w:
                sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
        x = signal.resample_poly(x, SR, sr)
        # trim silence (-40 dB re peak), keep 15 ms
        thr = 0.01 * np.max(np.abs(x)); idx = np.where(np.abs(x) > thr)[0]
        pad = int(0.015 * SR); x = x[max(0, idx[0] - pad): idx[-1] + pad]
        self.cache[text] = x
        return x

    def phrase(self, parts, gap=0.18):
        """parts: words / pauses (float seconds) joined with `gap` s of silence"""
        seg = []
        for i, p in enumerate(parts):
            if isinstance(p, (int, float)):
                seg.append(np.zeros(int(p * SR)))
            else:
                if i > 0 and isinstance(parts[i - 1], str):
                    seg.append(np.zeros(int(gap * SR)))
                seg.append(self.word(p))
        return np.concatenate(seg)

def speaker_shape(x):
    """cockpit-speaker voice: band-limit, presence, 3:1 compression above -24 dBFS, levelled"""
    b, a = signal.butter(4, 250, 'highpass', fs=SR); x = signal.lfilter(b, a, x)
    b, a = signal.butter(4, 6000, fs=SR); x = signal.lfilter(b, a, x)
    # presence peak +3 dB at 2.5 kHz (RBJ peaking EQ, Q 1)
    A = 10 ** (3 / 40); w0 = 2 * np.pi * 2500 / SR; al = np.sin(w0) / 2
    b = [1 + al * A, -2 * np.cos(w0), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w0), 1 - al / A]
    x = signal.lfilter(b, a, x)
    x = x / (np.max(np.abs(x)) + 1e-9)
    env = np.sqrt(signal.lfilter([1 - np.exp(-1 / (0.01 * SR))], [1, -np.exp(-1 / (0.01 * SR))], x ** 2)) + 1e-9
    db = 20 * np.log10(env); thr = -24
    gain_db = np.where(db > thr, (thr + (db - thr) / 3) - db, 0)
    x = x * 10 ** (gain_db / 20)
    return x

def voice_set(v):
    W = v.phrase
    s = {}
    s['V_SINKRATE'] = W(['Sink rate.', 0.32, 'Sink rate.'])
    s['V_PULLUP'] = np.concatenate([W(['Pull up!']), np.zeros(int(0.25 * SR))])
    s['V_TERRAIN2'] = W(['Terrain,', 0.22, 'terrain.'])
    s['V_TERRAIN'] = W(['Terrain.'])
    s['V_DONTSINK'] = W(["Don't sink.", 0.30, "Don't sink."])
    s['V_TOOLOW_TERRAIN'] = W(['Too low,', 0.10, 'terrain.'])
    s['V_TOOLOW_GEAR'] = W(['Too low,', 0.10, 'gear.'])
    s['V_TOOLOW_FLAPS'] = W(['Too low,', 0.10, 'flaps.'])
    s['V_GLIDESLOPE'] = W(['Glide slope.', 0.30, 'Glide slope.'])          # Mode 5 hard: 'GLIDESLOPE, GLIDESLOPE' every 3 s
    gs1 = W(['Glide slope.'])
    s['V_BANKANGLE'] = W(['Bank angle.', 0.30, 'Bank angle.'])
    s['V_CAUTION_TERRAIN'] = W(['Caution, terrain.', 0.35, 'Caution, terrain.'])
    s['V_TERRAIN_PULLUP'] = W(['Terrain,', 0.20, 'terrain.', 0.25, 'Pull up!'])
    ws = W(['Wind shear.', 0.25, 'Wind shear.', 0.25, 'Wind shear.'])
    calls = {'C_1000': 'One thousand.', 'C_500': 'Five hundred.', 'C_400': 'Four hundred.', 'C_300': 'Three hundred.',
             'C_200': 'Two hundred.', 'C_100': 'One hundred.', 'C_50': 'Fifty.', 'C_40': 'Forty.', 'C_30': 'Thirty.', 'C_20': 'Twenty.',
             'C_10': 'Ten.', 'C_APPRMIN': 'Approaching minimums.', 'C_MIN': 'Minimums.'}
    out = {k: norm(speaker_shape(x), -16) for k, x in s.items()}
    out['V_GLIDESLOPE_SOFT'] = norm(speaker_shape(gs1), -16) * 10 ** (-7 / 20)   # Mode 5 soft: one 'GLIDESLOPE' at 'half volume'
    out['V_WINDSHEAR'] = np.concatenate([tone_ws_siren(), np.zeros(int(0.15 * SR)), norm(speaker_shape(ws), -16)])
    for k, txt in calls.items():
        out[k] = norm(speaker_shape(W([txt])), -16)
    # traffic + weather build (2026-10-09): TCAS II version 7.0 voice messages (FAA 'Introduction to TCAS II Version 7' table of
    # RA aurals; TMJ 34 13.5.9: 'TCAS TEST', 'TCAS PASS', 'TCAS TEST FAIL'); 'TCAS' spoken as a word ('tee-cass')
    tc = 'Tee cass'
    tcas = {
        'R_TRAFFIC': ['Traffic,', 0.12, 'traffic.'],
        'R_CLIMB': ['Climb,', 0.12, 'climb.'],
        'R_DESCEND': ['Descend,', 0.12, 'descend.'],
        'R_CLIMB_X': ['Climb,', 0.10, 'crossing climb.', 0.30, 'Climb,', 0.10, 'crossing climb.'],
        'R_DESCEND_X': ['Descend,', 0.10, 'crossing descend.', 0.30, 'Descend,', 0.10, 'crossing descend.'],
        'R_CLIMB_NOW': ['Climb,', 0.10, 'climb now!', 0.30, 'Climb,', 0.10, 'climb now!'],
        'R_DESCEND_NOW': ['Descend,', 0.10, 'descend now!', 0.30, 'Descend,', 0.10, 'descend now!'],
        'R_INC_CLIMB': ['Increase climb,', 0.12, 'increase climb.'],
        'R_INC_DESCENT': ['Increase descent,', 0.12, 'increase descent.'],
        'R_MAINTAIN': ['Maintain vertical speed,', 0.12, 'maintain.'],
        'R_MAINTAIN_X': ['Maintain vertical speed,', 0.12, 'crossing maintain.'],
        'R_ADJUST': ['Adjust vertical speed,', 0.12, 'adjust.'],
        'R_MONITOR': ['Monitor vertical speed.'],
        'R_CLEAR': ['Clear of conflict.'],
        'R_TEST': [tc, 0.02, 'test.'],
        'R_PASS': [tc, 0.02, 'pass.'],
        'R_FAIL': [tc, 0.02, 'test', 0.02, 'fail.'],
    }
    for k, parts in tcas.items():
        out[k] = norm(speaker_shape(W(parts, gap=0.10)), -16)
    return out

# ----------------------------------------------------------------------------------------------------------------------------- table
# id: (generator key, loop, slot, what)   - slot order: the 12 documented custom_sound_NN first
SOUNDS = [
    ('T_TRIPLE', False, 'custom_sound_01', 'FWC triple chime - new red warning (TMJ 31 11.2.1)'),
    ('T_SINGLE', False, 'custom_sound_02', 'FWC single chime - new amber caution (TMJ 31 11.2.2)'),
    ('T_FIREBELL', True, 'custom_sound_03', 'FWC fire bell - engine fire (Fig. 31)'),
    ('T_CAVALRY', False, 'custom_sound_04', 'FWC cavalry charge - autopilot disconnect (Fig. 31)'),
    ('T_HILO', True, 'custom_sound_05', 'FWC alternating hi / lo - gear warning (Fig. 31)'),
    ('T_CCHORD', False, 'custom_sound_06', 'FWC C chord - altitude alert (Fig. 31)'),
    ('V_PULLUP', False, 'custom_sound_07', 'EGPWS "PULL UP" (Modes 1, 2)'),
    ('V_TERRAIN_PULLUP', False, 'custom_sound_08', 'EGPWS "TERRAIN TERRAIN PULL UP" (look-ahead warning)'),
    ('V_SINKRATE', False, 'custom_sound_09', 'EGPWS "SINK RATE SINK RATE" (Mode 1)'),
    ('V_TERRAIN2', False, 'custom_sound_10', 'EGPWS "TERRAIN TERRAIN" (Mode 2)'),
    ('V_GLIDESLOPE', False, 'custom_sound_11', 'EGPWS "GLIDESLOPE" hard (Mode 5)'),
    ('V_WINDSHEAR', False, 'custom_sound_12', 'EGPWS siren + "WINDSHEAR x3" (Mode 7)'),
    ('T_PULSHORN', True, 'custom_warning_cockpit_sound_01', 'FWC pulsing horn - T/O configuration warning (Fig. 31)'),
    ('T_CONTHORN', True, 'custom_warning_cockpit_sound_02', 'FWC continuous horn - overspeed (Fig. 31)'),
    ('S_SHAKER', True, 'custom_warning_cockpit_sound_03', 'stick shaker motor (SpsLogic)'),
    ('V_TERRAIN', False, 'custom_warning_headset_sound_01', 'EGPWS "TERRAIN" (Mode 2 after exit)'),
    ('V_DONTSINK', False, 'custom_warning_headset_sound_02', 'EGPWS "DON\'T SINK DON\'T SINK" (Mode 3)'),
    ('V_TOOLOW_TERRAIN', False, 'custom_warning_headset_sound_03', 'EGPWS "TOO LOW TERRAIN" (Mode 4, TCF)'),
    ('V_TOOLOW_GEAR', False, 'custom_warning_headset_sound_04', 'EGPWS "TOO LOW GEAR" (Mode 4A)'),
    ('V_TOOLOW_FLAPS', False, 'custom_warning_headset_sound_05', 'EGPWS "TOO LOW FLAPS" (Mode 4B)'),
    ('V_GLIDESLOPE_SOFT', False, 'custom_warning_headset_sound_06', 'EGPWS "GLIDESLOPE" soft (Mode 5)'),
    ('V_BANKANGLE', False, 'custom_warning_headset_sound_07', 'EGPWS "BANK ANGLE BANK ANGLE" (Mode 6)'),
    ('V_CAUTION_TERRAIN', False, 'custom_warning_headset_sound_08', 'EGPWS "CAUTION TERRAIN" x2 (look-ahead caution)'),
    ('C_1000', False, 'custom_instrument_sound_01', 'EGPWS callout 1000'),
    ('C_500', False, 'custom_instrument_sound_02', 'EGPWS callout 500'),
    ('C_400', False, 'custom_instrument_sound_03', 'EGPWS callout 400'),
    ('C_300', False, 'custom_instrument_sound_04', 'EGPWS callout 300'),
    ('C_200', False, 'custom_instrument_sound_05', 'EGPWS callout 200'),
    ('C_100', False, 'custom_instrument_sound_06', 'EGPWS callout 100'),
    ('C_50', False, 'custom_instrument_sound_07', 'EGPWS callout 50'),
    ('C_40', False, 'custom_instrument_sound_08', 'EGPWS callout 40'),
    ('C_30', False, 'custom_instrument_sound_09', 'EGPWS callout 30'),
    ('C_20', False, 'custom_instrument_sound_10', 'EGPWS callout 20'),
    ('C_10', False, 'custom_instrument_sound_11', 'EGPWS callout 10'),
    ('C_APPRMIN', False, 'custom_instrument_sound_12', 'EGPWS "APPROACHING MINIMUMS"'),
    ('C_MIN', False, 'custom_misc_sound_01', 'EGPWS "MINIMUMS"'),
    # traffic + weather build: TCAS voice (TCAS II v7.0)
    ('R_TRAFFIC', False, 'custom_misc_sound_02', 'TCAS "TRAFFIC, TRAFFIC" (TA)'),
    ('R_CLIMB', False, 'custom_misc_sound_03', 'TCAS "CLIMB, CLIMB"'),
    ('R_DESCEND', False, 'custom_misc_sound_04', 'TCAS "DESCEND, DESCEND"'),
    ('R_CLIMB_X', False, 'custom_misc_sound_05', 'TCAS "CLIMB, CROSSING CLIMB" x2'),
    ('R_DESCEND_X', False, 'custom_misc_sound_06', 'TCAS "DESCEND, CROSSING DESCEND" x2'),
    ('R_CLIMB_NOW', False, 'custom_misc_sound_07', 'TCAS "CLIMB, CLIMB NOW" x2 (reversal)'),
    ('R_DESCEND_NOW', False, 'custom_misc_sound_08', 'TCAS "DESCEND, DESCEND NOW" x2 (reversal)'),
    ('R_INC_CLIMB', False, 'custom_misc_sound_09', 'TCAS "INCREASE CLIMB, INCREASE CLIMB"'),
    ('R_INC_DESCENT', False, 'custom_misc_sound_10', 'TCAS "INCREASE DESCENT, INCREASE DESCENT"'),
    ('R_MAINTAIN', False, 'custom_misc_sound_11', 'TCAS "MAINTAIN VERTICAL SPEED, MAINTAIN"'),
    ('R_MAINTAIN_X', False, 'custom_misc_sound_12', 'TCAS "MAINTAIN VERTICAL SPEED, CROSSING MAINTAIN"'),
    ('R_ADJUST', False, 'custom_warning_cockpit_sound_04', 'TCAS "ADJUST VERTICAL SPEED, ADJUST" (v7.0 reduce / weakening)'),
    ('R_MONITOR', False, 'custom_warning_cockpit_sound_05', 'TCAS "MONITOR VERTICAL SPEED" (preventive RA)'),
    ('R_CLEAR', False, 'custom_warning_cockpit_sound_06', 'TCAS "CLEAR OF CONFLICT"'),
    ('R_TEST', False, 'custom_warning_cockpit_sound_07', 'TCAS "TCAS TEST" (TMJ 34 13.5.9.1)'),
    ('R_PASS', False, 'custom_warning_cockpit_sound_08', 'TCAS "TCAS PASS"'),
    ('R_FAIL', False, 'custom_warning_cockpit_sound_09', 'TCAS "TCAS TEST FAIL"'),
]
TONES = {'T_TRIPLE': tone_triple_chime, 'T_SINGLE': tone_single_chime, 'T_FIREBELL': tone_fire_bell, 'T_CAVALRY': tone_cavalry,
         'T_HILO': tone_hilo, 'T_CCHORD': tone_c_chord, 'T_PULSHORN': tone_pulsing_horn, 'T_CONTHORN': tone_cont_horn,
         'S_SHAKER': snd_shaker}

def env_sections(out):
    """v0.36: engine / APU / environment sections from make_env_sounds.py, if its sounds are built (env_manifest.json in the out dir).
    v1.85: the XML comes from make_env_sounds.env_xml() itself - the copy in env_manifest.json goes stale when that script changes
    (it had: out/sound.xml no longer matched the deployed one)"""
    if not os.path.exists(os.path.join(out, 'env_manifest.json')): return None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import make_env_sounds
    return make_env_sounds.env_xml()

def sound_xml(entries, env=None):
    L = ['<?xml version="1.0" encoding="utf-8" ?>',
         '<!-- DO328JET sounds - generated by gauges/aural/make_aural.py (traffic + weather build, 2026-10-09; v0.36 engine / APU /',
         '     environment sounds from make_env_sounds.py); do not edit by hand.',
         '     Alerts: WAV sounds started by L:DO328_SND_<ID> (systems host AuralLogic). -->',
         '<SoundInfo Version="0.1">']
    if env: L += env['sections']
    L += ['  <SimVarSounds>']
    if env: L += env['simvar_sounds']
    for e in entries:
        L.append(f'    <!-- {e["what"]} -->')
        L.append(f'    <Sound WwiseData="false" WwiseEvent="{e["slot"]}" FileName="{e["file"]}" LocalVar="{e["lvar"][2:]}" ViewPoint="Inside" '
                 f'Continuous="{"true" if e["loop"] else "false"}" BreakOnStop="true">')
        L.append('      <Range LowerBound="0.5" />')
        L.append('    </Sound>')
    if env: L += env.get('simvar_tail', [])          # v1.83 stall bangs (make_env_sounds.env_xml)
    L += ['  </SimVarSounds>', '</SoundInfo>', '']
    return '\n'.join(L)

def ts_table(entries):
    L = ['// DO328JET aural alerts - sound table GENERATED by gauges/aural/make_aural.py (do not edit by hand).',
         '// id -> L:var that starts the WAV (sound.xml), loop flag, clip length in ms (one-shots: how long the L:var stays 1).',
         'export interface AuralSound { lvar: string; loop: boolean; ms: number }',
         'export const AURAL: Record<string, AuralSound> = {']
    for e in entries:
        L.append(f"  {e['id']}: {{ lvar: '{e['lvar']}', loop: {'true' if e['loop'] else 'false'}, ms: {e['ms']} }},   // {e['what']}")
    L += ['};', '']
    return '\n'.join(L)

def xml_only(out):
    """rewrite sound.xml from manifest.json (no audio)"""
    m = json.load(open(os.path.join(out, 'manifest.json')))
    open(os.path.join(out, 'sound.xml'), 'w').write(sound_xml(m['entries'], env_sections(out)))

def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--xml-only':           # v1.85: python3 make_aural.py --xml-only <out dir>  (no audio, no Piper)
        xml_only(sys.argv[2]); print('sound.xml ->', sys.argv[2]); return
    ap = argparse.ArgumentParser()
    ap.add_argument('--piper', required=True); ap.add_argument('--voice', required=True); ap.add_argument('--speaker', type=int, required=True)
    ap.add_argument('--length', type=float, default=1.08)
    ap.add_argument('--out', required=True); ap.add_argument('--ts', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    v = Voice(a.piper, a.voice, a.speaker, a.length)
    clips = {k: f() for k, f in TONES.items()}
    clips.update(voice_set(v))
    entries = []
    for sid, loop, slot, what in SOUNDS:
        x = clips[sid]; fn = 'do328_' + sid.lower()
        write(os.path.join(a.out, fn + '.wav'), x)
        entries.append({'id': sid, 'file': fn, 'slot': slot, 'loop': loop, 'what': what, 'lvar': 'L:DO328_SND_' + sid,
                        'ms': int(round(len(x) / SR * 1000))})
    open(os.path.join(a.out, 'sound.xml'), 'w').write(sound_xml(entries, env_sections(a.out)))
    open(a.ts, 'w').write(ts_table(entries))
    json.dump({'speaker': a.speaker, 'length_scale': a.length, 'entries': entries}, open(os.path.join(a.out, 'manifest.json'), 'w'), indent=1)
    print(len(entries), 'sounds ->', a.out)

if __name__ == '__main__':
    main()

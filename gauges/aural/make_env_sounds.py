"""DO328JET engine / APU / environment sounds (v0.36, 2026-10-09; v1.99GS 2026-12-31).

Everything is synthesised here from noise and oscillators - no recordings.  Shapes follow the physics of a small two-shaft turbofan
(PW306B: single fan, N1 / N2), of the GTCP36-150 APU and of the cockpit; levels and timbres ESTIMATED by ear:
  ENG FAN    (N1) broadband fan noise + the blade-passing tone and its 2nd harmonic, light buzz-saw tones at high N1;
  ENG CORE   (N2) compressor whine: tonal line with two sidebands + upper harmonic, the 'tea-kettle' of a turbofan spooling;
  ENG ROAR   (N1, outside) exhaust jet roar: low broadband rumble with slow turbulence modulation;
  ENG LIGHT  light-off 'whoomp' (engine start, combustion starts) - low noise burst;
  APU START / RUN / STOP  GTCP36-150 whine following ApuLogic.ts timings (0-100 % in ~29 s, spin-down tau 11 s from 100 %);
  WIND       airflow noise in the cockpit (IAS), GROUND ROLL rumble with expansion-joint thumps, TOUCHDOWN thump + tyre chirp,
  GEAR UP / DOWN  hydraulic motor + door / uplock / downlock clunks (6 / 8 s, contact-point times), GEAR AIR  gear-out buffet rumble,
  FLAPS      flap power-unit whine (plays while the flaps move).
The loops are rendered at a reference shaft speed (ENG FAN / ROAR at N1 80 %, ENG CORE at N2 80 %) and the sim scales them with
<PitchCurve> / <VolumeCurve> (frequency ratio; percent volume) on the engine SimVars - sound.xml sections written by env_xml().
Inside variants: cockpit transmission (low-pass ~1.2 kHz, -8 dB), the rear-mounted engines are heard mostly as fan / core whine.

v1.99GS (2026-12-31, freeware / open-source release; the author: "Yes use the generated sounds"): the recorded APU (v0.90s / v1.99AS) and
engine layers (v1.99ES / v1.99ST) are gone - the engines are the v0.36 synthesised set again (fan + core + roar, light-off transition)
and the APU is the v0.36 synthesised start / run / stop, keeping the v0.90s outside / cockpit split (cockpit clips = the cockpit filter
of the synthesised ones, level matched to the cockpit APU of v1.99CB).  The clips are rendered in the v0.36 order from one seeded RNG,
so every file is byte-identical to its v0.36 build.

  python3 make_env_sounds.py <out dir>      -> WAVs + env_manifest.json (make_aural.py sound_xml() adds the sections)
  (the v1.83 stall WAVs: make_stall_sound.py <out dir>; their sound.xml entries come from env_xml() too)
"""
import json, os, sys
import numpy as np
from scipy import signal

SR = 44100
RNG = np.random.default_rng(328)


def t_(d):
    return np.arange(int(d * SR)) / SR


def norm(x, rms_db=-20.0, peak_db=-1.0):
    x = x - np.mean(x)
    r = np.sqrt(np.mean(x ** 2)) or 1e-9
    x = x * (10 ** (rms_db / 20) / r)
    p = np.max(np.abs(x)); lim = 10 ** (peak_db / 20)
    return x * (lim / p) if p > lim else x


def write(path, x):
    import wave
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())


def bp(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def lp(x, f, order=4):
    sos = signal.butter(order, f, 'lowpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, 'highpass', fs=SR, output='sos'); return signal.sosfilt(sos, x)


def pink(n):
    w = RNG.standard_normal(n); f = np.fft.rfft(w); k = np.arange(len(f)); k[0] = 1
    return np.fft.irfft(f / np.sqrt(k), n)


def slow_mod(n, rate=1.5, depth=0.25):
    """smooth random amplitude modulation (turbulence)"""
    m = lp(RNG.standard_normal(n), rate, 2); m = m / (np.max(np.abs(m)) or 1)
    return 1.0 + depth * m


def loopify(x, period_s, xf=0.08):
    """seamless loop of period_s from a longer render (crossfade the tail into the head)"""
    n = int(period_s * SR); m = int(xf * SR); s = (len(x) - n - m) // 2
    body = x[s:s + n].copy(); w = np.linspace(0, 1, m)
    body[:m] = x[s + n:s + n + m] * (1 - w) + body[:m] * w
    return body


def tone(f, d, jitter=0.002, amp_mod=0.05):
    """slightly wandering tonal line"""
    n = int(d * SR); fm = f * (1 + jitter * lp(RNG.standard_normal(n), 3, 2) / 0.3)
    ph = 2 * np.pi * np.cumsum(fm) / SR
    return np.sin(ph) * slow_mod(n, 4, amp_mod)


def inside_loop(x, gain_db):
    """inside() for a seamless loop: filtered over three periods, the middle one kept (no filter start-up at the loop seam)"""
    n = len(x); return inside(np.tile(x, 3), gain_db)[n:2 * n]


def inside(x, gain_db=-8.0):
    """cockpit transmission: low-pass, a little low-mid body"""
    y = lp(x, 1200, 3) + 0.35 * bp(x, 150, 500, 2)
    return y * 10 ** (gain_db / 20)


# ------------------------------------------------------------------------------------------------------------------ engines
BPF_80 = 2300.0          # fan blade-passing frequency at the reference N1 80 % (ESTIMATED: ~24 blades x ~5,750 rpm)
CORE_80 = 6200.0         # dominant compressor tone at N2 80 % (ESTIMATED)


def eng_fan(d=6.0):
    n = int(d * SR)
    broad = bp(pink(n), 180, 9000, 2) * 1.0
    bpf = tone(BPF_80, d, 0.0015, 0.08) * 0.22 + tone(2 * BPF_80, d, 0.0015, 0.1) * 0.08
    buzz = sum(tone(BPF_80 * k / 6, d, 0.002, 0.2) * 0.025 / k ** 0.3 for k in range(2, 6))     # weak shaft-order tones
    x = (broad * slow_mod(n, 1.2, 0.12) + bpf + buzz)
    return loopify(x, 4.0)


def eng_core(d=6.0):
    n = int(d * SR)
    w = tone(CORE_80, d, 0.001, 0.06) * 0.30 + tone(CORE_80 * 0.97, d, 0.001, 0.1) * 0.10 + tone(CORE_80 * 1.03, d, 0.001, 0.1) * 0.10
    w += tone(CORE_80 * 0.5, d, 0.001, 0.08) * 0.10 + tone(CORE_80 * 1.5, d, 0.001, 0.1) * 0.05
    hiss = bp(RNG.standard_normal(n), 3000, 12000, 2) * 0.25
    return loopify(w + hiss, 4.0)


def eng_roar(d=8.0):
    n = int(d * SR)
    x = lp(pink(n), 700, 3) * slow_mod(n, 2.5, 0.35) + 0.25 * bp(RNG.standard_normal(n), 600, 2500, 2) * slow_mod(n, 6, 0.4)
    return loopify(x, 6.0, 0.15)


def eng_light(d=2.2):
    t = t_(d); n = len(t)
    env = np.minimum(1, t / 0.06) * np.exp(-t / 0.55)
    x = lp(pink(n), 260, 3) * env * 3.0 + bp(RNG.standard_normal(n), 300, 1500, 2) * np.exp(-t / 0.18) * 0.4
    return x


# ------------------------------------------------------------------------------------------------------------------ APU
APU_F100 = 3100.0        # GTCP36 whine at 100 % (ESTIMATED)


def apu_n_start(t):
    """ApuLogic.ts start schedule (k = 1): 0-10 % 3 %/s, 10-50 % 3.4 %/s, 50-94.5 % 4 %/s, then 2 %/s"""
    n = np.zeros_like(t); v = 0.0; out = []
    for i, ti in enumerate(t):
        dn = 3.0 if v < 10 else 3.4 if v < 50 else 4.0 if v < 94.5 else 2.0
        v = min(100.0, v + dn / SR); out.append(v)
    return np.array(out)


def apu_voice(npct, lit):
    """APU sound for an N trace (percent): whine at N/100 x APU_F100 + broadband + combustion rumble once lit"""
    f = APU_F100 * np.maximum(npct, 0.5) / 100.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    whine = np.sin(ph) * 0.25 + np.sin(2 * ph) * 0.07 + np.sin(0.5 * ph) * 0.06
    lvl = np.clip(npct / 100.0, 0, 1)
    broad = bp(pink(len(npct)), 200, 7000, 2) * 0.9
    rumble = lp(pink(len(npct)), 400, 2) * 1.2 * lit
    return (whine * (0.2 + 0.8 * lvl) + broad * (0.15 + 0.85 * lvl ** 1.5) + rumble * lvl) * (0.15 + 0.85 * lvl)


def apu_start():
    t = t_(29.5); npct = apu_n_start(t); lit = (npct >= 10).astype(float)
    lit = lp(lit, 3, 1)
    starter = np.sin(2 * np.pi * np.cumsum(900 + 30 * npct) / SR) * 0.06 * (npct < 50)    # starter / generator hum
    return apu_voice(npct, lit) + starter


def apu_run():
    t = t_(6.0); npct = np.full(len(t), 100.0)
    return loopify(apu_voice(npct, np.ones(len(t))), 4.0)


def apu_stop():
    t = t_(38.0); npct = 100.0 * np.exp(-0.09 * t) - (0.3 / 0.09) * (1 - np.exp(-0.09 * t)); npct = np.maximum(npct, 0)
    x = apu_voice(npct, np.clip((npct - 40) / 20, 0, 1))
    x[-int(0.05 * SR):] *= np.linspace(1, 0, int(0.05 * SR))
    return x


# ------------------------------------------------------------------------------------------------------------------ environment
def wind(d=8.0):
    n = int(d * SR)
    x = bp(pink(n), 250, 4000, 2) * slow_mod(n, 0.8, 0.3) + 0.3 * bp(RNG.standard_normal(n), 1500, 6000, 2) * slow_mod(n, 2, 0.4)
    return loopify(x, 6.0, 0.2)


def ground_roll(d=6.0):
    n = int(d * SR); t = t_(d)
    x = lp(pink(n), 300, 3) * slow_mod(n, 3, 0.3)
    for tk in np.arange(0.35, d, 0.9):                            # concrete joints (spacing / speed scaled by the pitch curve)
        k = (t >= tk); x += k * lp(RNG.standard_normal(n), 120, 2) * np.exp(-np.maximum(t - tk, 0) / 0.05) * 3.0
    return loopify(x, 3.6, 0.1)


def touchdown():
    t = t_(1.6); n = len(t)
    thump = lp(pink(n), 140, 3) * np.minimum(1, t / 0.01) * np.exp(-t / 0.18) * 4.0
    chirp = bp(RNG.standard_normal(n), 900, 4500, 2) * np.minimum(1, t / 0.02) * np.exp(-t / 0.12) * 0.6
    rattle = bp(RNG.standard_normal(n), 300, 1500, 2) * np.exp(-t / 0.35) * 0.2
    return thump + chirp + rattle


def clunk(n, at, big=1.0):
    t = np.arange(n) / SR; k = t >= at; tt = np.maximum(t - at, 0)
    return k * (lp(pink(n), 220, 3) * np.exp(-tt / 0.07) * 3.0 * big + bp(RNG.standard_normal(n), 800, 3000, 2) * np.exp(-tt / 0.03) * 0.5 * big)


def hyd_motor(n, ramp=0.4):
    t = np.arange(n) / SR; f = 175.0 * (1 + 0.04 * np.minimum(1, t / ramp))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * 0.3 + np.sin(2 * ph) * 0.15 + np.sin(3 * ph) * 0.06 + bp(RNG.standard_normal(n), 300, 2500, 2) * 0.25
    env = np.minimum(1, t / ramp) * np.minimum(1, (t[-1] - t) / 0.3)
    return x * env


def gear(up=True):
    d = 6.5 if up else 8.5; n = int(d * SR)
    x = hyd_motor(n) * 0.6 + lp(pink(n), 250, 2) * 0.5 * np.minimum(1, np.arange(n) / SR / 1.5)
    if up: x += clunk(n, 0.25, 0.6) + clunk(n, d - 0.9, 1.0) + clunk(n, d - 0.45, 0.7)      # unlock, uplocks, doors closed
    else: x += clunk(n, 0.3, 0.8) + clunk(n, d - 1.0, 1.2) + clunk(n, d - 0.6, 0.6)          # uplock release, downlocks
    return x


def gear_air(d=6.0):
    n = int(d * SR)
    return loopify(lp(pink(n), 500, 3) * slow_mod(n, 5, 0.5) + 0.2 * bp(RNG.standard_normal(n), 400, 1800, 2) * slow_mod(n, 9, 0.6), 4.0)


def flaps(d=6.0):
    n = int(d * SR); t = t_(d); f = 410.0
    ph = 2 * np.pi * f * t
    x = np.sin(ph) * 0.25 + np.sin(2 * ph) * 0.12 + np.sin(3.02 * ph) * 0.05 + bp(RNG.standard_normal(n), 500, 3500, 2) * 0.2
    return loopify(x * slow_mod(n, 2, 0.08), 4.0)


# ------------------------------------------------------------------------------------------------------------------ build
# v1.99GS APU levels: the run loop at the v0.36 -24 dBFS RMS; the start is scaled so its last 2 s and the shutdown so its first 2 s
# match the run loop (v0.36 normalised each clip on its own: a 5 dB step at start -> run and 8 dB at run -> stop).  Cockpit clips = the
# cockpit filter of the outside clips + APU_IN_DB: set so the cockpit run loop is as loud as the cockpit APU of v1.99CB (-37.9 dBFS RMS;
# the synthesised APU is mostly above the 1.2 kHz cockpit low-pass, hence the + gain).
APU_RUN_DB, APU_IN_DB = -24.0, 4.3
_R = {}                                   # the levelled outside APU clips (the cockpit clips are filtered from them, no 2nd render)
# id: (render, rms dB / 'APU' = levelled in main() / None = level kept (cockpit APU), loop)
CLIPS = {
    'ENG_FAN_OUT': (lambda: eng_fan(), -18, True), 'ENG_FAN_IN': (lambda: inside(eng_fan(), -6), -24, True),
    'ENG_CORE_OUT': (lambda: eng_core(), -21, True), 'ENG_CORE_IN': (lambda: inside(eng_core(), -4), -26, True),
    'ENG_ROAR_OUT': (lambda: eng_roar(), -16, True), 'ENG_LIGHT': (lambda: eng_light(), -16, False),
    'APU_START': (apu_start, 'APU', False), 'APU_RUN': (apu_run, APU_RUN_DB, True), 'APU_STOP': (apu_stop, 'APU', False),
    'APU_START_IN': (lambda: inside(_R['APU_START'], APU_IN_DB), None, False),
    'APU_RUN_IN': (lambda: inside_loop(_R['APU_RUN'], APU_IN_DB), None, True),
    'APU_STOP_IN': (lambda: inside(_R['APU_STOP'], APU_IN_DB), None, False),
    'WIND': (wind, -22, True), 'ROLL': (ground_roll, -20, True), 'TOUCHDOWN': (touchdown, -14, False),
    'GEAR_UP': (lambda: gear(True), -20, False), 'GEAR_DOWN': (lambda: gear(False), -20, False), 'GEAR_AIR': (gear_air, -22, True),
    'FLAPS': (flaps, -27, True),
}
FILE = {k: 'do328_x_' + k.lower() for k in CLIPS}


def curve(kind, simvar, units, index, pts):
    idx = '' if index is None else ' Index="%d"' % index
    if simvar.startswith('L:'):          # v1.99ST: a local variable (the A2A-style LocalVar curve inside EngineSoundStates)
        return (['      <%s LocalVar="%s">' % (kind, simvar[2:])] +
                ['        <Point SimValue="%g" Output="%g" />' % p for p in pts] + ['      </%s>' % kind])
    return (['      <%s SimVar="%s" Units="%s"%s>' % (kind, simvar, units, idx)] +
            ['        <Point SimValue="%g" Output="%g" />' % p for p in pts] + ['      </%s>' % kind])


# reference N1 / N2 80 % = ratio 1.0
FAN_PITCH = [(0, 0.30), (20, 0.40), (50, 0.66), (80, 1.0), (100, 1.22)]
FAN_VOL = [(0, 0), (8, 6), (20, 28), (50, 55), (80, 80), (100, 100)]
CORE_PITCH = [(0, 0.15), (15, 0.25), (40, 0.52), (60, 0.76), (80, 1.0), (100, 1.2)]
CORE_VOL = [(0, 0), (4, 10), (15, 40), (55, 60), (80, 66), (100, 70)]
ROAR_PITCH = [(0, 0.7), (40, 0.85), (80, 1.0), (100, 1.08)]
ROAR_VOL = [(0, 0), (20, 10), (40, 30), (70, 65), (100, 100)]

def env_xml():
    """sound.xml sections for the engine / APU / environment sounds (inserted by make_aural.sound_xml)"""
    E = ['  <EngineSoundStates>',
         '    <!-- v0.36 engines (make_env_sounds.py, synthesised): custom engine slots, every engine state on, level / pitch from N1 / N2',
         '         (spool-up and spool-down follow the shafts) -->']
    slot = 1
    for e in (1, 2):
        for fid, vp, sv, pc, vc in (('ENG_FAN_OUT', 'Outside', 'TURB ENG N1', FAN_PITCH, FAN_VOL), ('ENG_FAN_IN', 'Inside', 'TURB ENG N1', FAN_PITCH, FAN_VOL),
                                    ('ENG_CORE_OUT', 'Outside', 'TURB ENG N2', CORE_PITCH, CORE_VOL), ('ENG_CORE_IN', 'Inside', 'TURB ENG N2', CORE_PITCH, CORE_VOL),
                                    ('ENG_ROAR_OUT', 'Outside', 'TURB ENG N1', ROAR_PITCH, ROAR_VOL)):
            E.append('    <Sound WwiseData="false" WwiseEvent="custom_engine_sound_%02d" FileName="%s" EngineIndex="%d" ViewPoint="%s" '
                     'StateOff="true" StateStart="true" StateOn="true" Continuous="true">' % (slot, FILE[fid], e, vp))
            E += curve('PitchCurve', sv, 'PERCENT', e, pc) + curve('VolumeCurve', sv, 'PERCENT', e, vc) + ['    </Sound>']
            slot += 1
    E += ['  </EngineSoundStates>', '  <EngineSoundTransitions>']
    for e in (1, 2):
        E.append('    <Sound WwiseData="false" WwiseEvent="custom_engine_sound_%02d" FileName="%s" EngineIndex="%d" StateFrom="Start" StateTo="On" />'
                 % (slot, FILE['ENG_LIGHT'], e)); slot += 1
    E += ['  </EngineSoundTransitions>']
    S = ['    <!-- v1.99GS APU, synthesised GTCP36-150 (v0.36 clips; ApuLogic.ts L:DO328_APU_STATE 1 starting / 2 running / 3 stopping): outside slots 01-03,',
         '         inside (cockpit transmission) 05-07; the start fades out over 3 s when the APU reaches 100 % while the run loop starts,',
         '         the run loop fades over 1 s into the shutdown -->']
    for vp, base, sfx in (('Outside', 1, ''), ('Inside', 5, '_IN')):
        for i, (fid, lo, hi, cont, fade) in enumerate((('APU_START', 0.5, 1.5, False, 3.0), ('APU_RUN', 1.5, 2.5, True, 1.0),
                                                      ('APU_STOP', 2.5, 3.5, False, 0.0))):
            fo = ' FadeOutType="2" FadeOutTime="%g"' % fade if fade else ''
            S += ['    <Sound WwiseData="false" WwiseEvent="custom_ground_sound_%02d" FileName="%s" LocalVar="DO328_APU_STATE" ViewPoint="%s" '
                  'Continuous="%s" BreakOnStop="true"%s>' % (base + i, FILE[fid + sfx], vp, 'true' if cont else 'false', fo),
                  '      <Range LowerBound="%g" UpperBound="%g" />' % (lo, hi), '    </Sound>']
    S += ['    <!-- v0.36 gear out in the airflow: rumble from 5 % extension, level with IAS -->',
          '    <Sound WwiseData="false" WwiseEvent="custom_ground_sound_04" FileName="%s" SimVar="GEAR TOTAL PCT EXTENDED" Units="PERCENT OVER 100" '
          'Index="0" Continuous="true" ViewPoint="Inside">' % FILE['GEAR_AIR'],
          '      <Range LowerBound="0.05" />',
          '      <Requires SimVar="SIM ON GROUND" Units="BOOL" Index="0">', '        <Range UpperBound="0.5" />', '      </Requires>']
    S += curve('VolumeCurve', 'AIRSPEED INDICATED', 'KNOTS', None, [(0, 0), (80, 15), (140, 45), (200, 80)]) + ['    </Sound>']
    G = ['  <GroundSounds>',
         '    <!-- v0.36 (make_env_sounds.py) -->',
         '    <Sound WwiseData="false" WwiseEvent="WIND_SOUND" FileName="%s" ViewPoint="Inside">' % FILE['WIND']]
    G += curve('VolumeCurve', 'AIRSPEED INDICATED', 'KNOTS', None, [(0, 0), (40, 5), (120, 30), (200, 55), (300, 80)])
    G += curve('PitchCurve', 'AIRSPEED INDICATED', 'KNOTS', None, [(0, 0.7), (150, 0.95), (300, 1.25)]) + ['    </Sound>']
    G += ['    <Sound WwiseData="false" WwiseEvent="GROUND_ROLL" FileName="%s">' % FILE['ROLL']]
    G += curve('VolumeCurve', 'GROUND VELOCITY', 'KNOTS', None, [(0, 0), (3, 8), (30, 40), (80, 70), (140, 90)])
    G += curve('PitchCurve', 'GROUND VELOCITY', 'KNOTS', None, [(0, 0.6), (30, 0.85), (140, 1.3)]) + ['    </Sound>']
    for ev in ('CENTER_TOUCHDOWN', 'LEFT_TOUCHDOWN', 'RIGHT_TOUCHDOWN'):
        G.append('    <Sound WwiseData="false" WwiseEvent="%s" FileName="%s" />' % (ev, FILE['TOUCHDOWN']))
    G += ['  </GroundSounds>', '  <MiscellaneousSounds>',
          '    <!-- v0.36: gear hydraulics + locks, flap power unit (play while the gear / flaps move) -->',
          '    <Sound WwiseData="false" WwiseEvent="GEAR_UP" FileName="%s" ViewPoint="Inside" />' % FILE['GEAR_UP'],
          '    <Sound WwiseData="false" WwiseEvent="GEAR_DOWN" FileName="%s" ViewPoint="Inside" />' % FILE['GEAR_DOWN'],
          '    <Sound WwiseData="false" WwiseEvent="FLAPS" FileName="%s" ViewPoint="Inside" />' % FILE['FLAPS'],
          '  </MiscellaneousSounds>']
    # v1.83 compressor-stall surge bang (FadecLogic L:DO328_SND_ENG_STALL_1 / 2; WAVs from make_stall_sound.py), outside + cockpit per engine,
    # after the alert sounds in <SimVarSounds> (v1.85: folded in here - v1.83 hand-patched the deployed sound.xml, mk_sound_v183.py)
    T = ['    <!-- v1.83 compressor stall surge bang (FadecLogic; make_stall_sound.py) - outside + cockpit, per engine -->']
    for k, (n, vp, f) in enumerate([(1, 'Outside', 'do328_x_eng_stall'), (2, 'Outside', 'do328_x_eng_stall'), (1, 'Inside', 'do328_x_eng_stall_in'),
                                    (2, 'Inside', 'do328_x_eng_stall_in')]):
        T += ['    <Sound WwiseData="false" WwiseEvent="custom_ground_sound_%02d" FileName="%s" LocalVar="DO328_SND_ENG_STALL_%d" ViewPoint="%s" '
              'Continuous="false" BreakOnStop="false">' % (8 + k, f, n, vp), '      <Range LowerBound="0.5" />', '    </Sound>']
    return {'sections': E + G, 'simvar_sounds': S, 'simvar_tail': T}


def _rms(x): return float(np.sqrt(np.mean(x ** 2)))


def _peak(x):
    p = np.max(np.abs(x)); return x * (10 ** (-1 / 20) / p) if p > 10 ** (-1 / 20) else x


def main(out):
    os.makedirs(out, exist_ok=True); man = {}; X = {}
    for k, (fn, db, loop) in CLIPS.items():          # render in the v0.36 order (one RNG stream)
        if k.startswith('APU_') and k.endswith('_IN'): continue
        x = fn()
        X[k] = x if db == 'APU' else norm(x, db)
    n2 = 2 * SR; run = _rms(X['APU_RUN'])                   # v1.99GS: start tail / shutdown head at the run-loop level
    X['APU_START'] = _peak(X['APU_START'] * run / _rms(X['APU_START'][-n2:]))
    X['APU_STOP'] = _peak(X['APU_STOP'] * run / _rms(X['APU_STOP'][:n2]))
    _R.update({k: X[k] for k in ('APU_START', 'APU_RUN', 'APU_STOP')})
    for k in ('APU_START_IN', 'APU_RUN_IN', 'APU_STOP_IN'): X[k] = _peak(CLIPS[k][0]())
    for k, (fn, db, loop) in CLIPS.items():
        x = X[k]; write(os.path.join(out, FILE[k] + '.wav'), x)
        man[k] = {'file': FILE[k], 'loop': loop, 's': round(len(x) / SR, 2)}
    json.dump({'clips': man, 'xml': env_xml()}, open(os.path.join(out, 'env_manifest.json'), 'w'), indent=1)
    return man


if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else 'out'), indent=1))

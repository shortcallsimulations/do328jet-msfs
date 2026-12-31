# Offline preview of the sim's legacy engine-sound mixing (sound.xml <EngineSoundStates> + <EngineSoundTransitions>, WAV loops):
# every <Sound> of one engine plays its loop at playback rate = PitchCurve(simvar) and amplitude = VolumeCurve(simvar) / 100 (linear
# interpolation between the points, held flat outside them), mixed for one ViewPoint.  The transition sound (Start -> On) plays once
# when N2 crosses LIGHT_N2.  A scripted start / idle / take-off / idle / shut-down profile (PW306-class shaft speeds, ESTIMATED) drives
# N1 / N2.  Used to listen to a sound set before it goes into the sim (today's synthetic layers = the baseline; recorded layers later).
#   python3 eng_mix_sim.py <sound.xml> <wav dir> <out prefix> [--engines 1|2]
import sys, os, re, json, subprocess, numpy as np
import xml.etree.ElementTree as ET
from scipy.io import wavfile
XMLP, WD, OUTP = sys.argv[1:4]; NENG = 2 if '--engines' in sys.argv and sys.argv[sys.argv.index('--engines') + 1] == '2' else 1
SR = 44100
def load(name):
    sr, x = wavfile.read(os.path.join(WD, name + '.wav')); x = x.astype(np.float64)
    if x.ndim > 1: x = x.mean(1)
    x /= 32768.0 if np.abs(x).max() > 1.5 else 1.0
    if sr != SR:
        from scipy.signal import resample_poly; from math import gcd; g = gcd(sr, SR); x = resample_poly(x, SR // g, sr // g)
    return x
def curve(el):
    pts = sorted((float(p.get('SimValue')), float(p.get('Output'))) for p in el.findall('Point'))
    return np.array([p[0] for p in pts]), np.array([p[1] for p in pts]), el.get('SimVar')
root = ET.parse(XMLP).getroot()
LAYERS = []
for s in root.find('EngineSoundStates').findall('Sound'):
    if int(s.get('EngineIndex', '1')) > NENG: continue
    pc = curve(s.find('PitchCurve')) if s.find('PitchCurve') is not None else None; vc = curve(s.find('VolumeCurve')) if s.find('VolumeCurve') is not None else None
    LAYERS.append({'file': s.get('FileName'), 'eng': int(s.get('EngineIndex', '1')), 'view': s.get('ViewPoint', 'Outside'), 'pitch': pc, 'vol': vc})
_tr = root.find('EngineSoundTransitions'); TRANS = [{'file': s.get('FileName'), 'eng': int(s.get('EngineIndex', '1'))} for s in (_tr if _tr is not None else [])]
# ---- N1 / N2 profile: start / idle / take-off / idle / shut-down
# our sim's start (2026-10-07 cold & dark test): N2 0 -> 8.6 -> 17 % light-off -> 43 % starter cut-out -> 58 % idle in ~25 s; idle N1 ~25 %
KN = [(0, 0, 0), (2, 0, 1), (6, 0, 8.6), (11, 1, 17), (17, 9, 43), (24, 22, 56), (27, 25, 58), (45, 25, 58), (51, 92, 95), (53, 95, 96),
      (67, 95, 96), (75, 26, 59), (82, 25, 58), (86, 25, 58), (90, 16, 44), (98, 7, 25), (108, 2, 10), (118, 0, 2), (124, 0, 0)]
LIGHT_N2 = 17.0
T = np.arange(int(KN[-1][0] * SR)) / SR
N1 = np.interp(T, [k[0] for k in KN], [k[1] for k in KN]); N2 = np.interp(T, [k[0] for k in KN], [k[2] for k in KN])
from scipy.ndimage import uniform_filter1d
N1 = uniform_filter1d(N1, int(1.5 * SR)); N2 = uniform_filter1d(N2, int(1.5 * SR))
SV = {'TURB ENG N1': N1, 'TURB ENG N2': N2}
def play(x, rate):
    ph = np.cumsum(rate); ph = ph % len(x); i0 = np.floor(ph).astype(np.int64); f = ph - i0; i1 = (i0 + 1) % len(x)
    return x[i0] * (1 - f) + x[i1] * f
REP = {'layers': [], 'profile_s': KN}
for view in ('Outside', 'Inside'):
    mix = np.zeros(len(T))
    for L in LAYERS:
        if L['view'] != view: continue
        x = load(L['file'])
        xs, ys, sv = L['pitch']; rate = np.interp(SV[sv], xs, ys) if L['pitch'] else np.ones(len(T))
        xs, ys, sv = L['vol']; amp = np.interp(SV[sv], xs, ys) / 100.0 if L['vol'] else np.ones(len(T))
        y = play(x, rate) * amp; mix += y
        REP['layers'].append({'view': view, 'file': L['file'], 'eng': L['eng'], 'peak_amp': round(float(amp.max()), 3)})
    if view == 'Outside':
        for tr in TRANS:
            i = int(np.argmax(N2 >= LIGHT_N2)); x = load(tr['file']); mix[i:i + len(x)] += x[:len(mix) - i]
    pk = np.abs(mix).max(); mix = mix / max(pk, 1e-9) * 0.89
    # per-second loudness trace (dB re full scale RMS) to spot jumps between layers
    w = SR // 2; rms = np.sqrt(np.convolve(mix ** 2, np.ones(w) / w, 'valid')[::w]); REP[view + '_rms_db_per_0.5s'] = np.round(20 * np.log10(rms + 1e-9), 1).tolist()
    wav = OUTP + '_%s.wav' % view.lower(); wavfile.write(wav, SR, (mix * 32767).astype(np.int16))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-b:a', '160k', OUTP + '_%s.mp3' % view.lower()], check=True)
json.dump(REP, open(OUTP + '_report.json', 'w'), indent=1); print('ok', OUTP)

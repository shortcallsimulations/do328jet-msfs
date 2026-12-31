"""DO328JET v1.83 compressor-stall surge bang (synthesised - the author: 'Synthesize originals'; nothing recorded or borrowed).
A surge is a sharp report from the engine: the compressor flow reverses for a few ms and the combustor blows back.  Here: a low
thump (55 -> 38 Hz, 80 ms decay), a broadband crack (20 ms, > 700 Hz) and a short rumbling chuff (100 - 1500 Hz, 150 ms decay).
Outside: full band; inside (cockpit, rear-mounted engines): low-passed 900 Hz, -7 dB.  44.1 kHz 16-bit PCM mono, 0.65 s.
  python3 make_stall_sound.py <out dir>  ->  do328_x_eng_stall.wav, do328_x_eng_stall_in.wav"""
import sys, os, wave
import numpy as np
from scipy import signal
SR = 44100; RNG = np.random.default_rng(1983)
def write(path, x):
    y = np.clip(x, -1, 1); y = (y * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
def bp(x, lo, hi): return signal.sosfilt(signal.butter(4, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f): return signal.sosfilt(signal.butter(4, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return signal.sosfilt(signal.butter(2, f, 'high', fs=SR, output='sos'), x)
d = 0.65; t = np.arange(int(d * SR)) / SR
att = 1 - np.exp(-t / 0.002)                                        # 2 ms attack (no click)
f = 38 + 17 * np.exp(-t / 0.06); ph = 2 * np.pi * np.cumsum(f) / SR
thump = np.sin(ph) * np.exp(-t / 0.08) * att
crack = hp(RNG.standard_normal(len(t)), 700) * np.exp(-t / 0.012) * att
chuff = bp(RNG.standard_normal(len(t)), 100, 1500) * np.exp(-t / 0.15) * (1 + 0.3 * np.sin(2 * np.pi * 23 * t)) * att
x = 1.0 * thump / np.max(np.abs(thump)) + 0.55 * crack / np.max(np.abs(crack)) + 0.45 * chuff / np.max(np.abs(chuff))
x[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))           # fade out the last 30 ms
out = x / np.max(np.abs(x)) * 10 ** (-1 / 20)
inn = lp(x, 900); inn = inn / np.max(np.abs(inn)) * 10 ** (-8 / 20)
o = sys.argv[1]; os.makedirs(o, exist_ok=True)
write(os.path.join(o, 'do328_x_eng_stall.wav'), out); write(os.path.join(o, 'do328_x_eng_stall_in.wav'), inn)
print('ok', len(t) / SR, 's')

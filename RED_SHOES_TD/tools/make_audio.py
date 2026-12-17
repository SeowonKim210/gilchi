"""RED SHOES · 임시 사운드 합성 (BGM 4종 + 효과음). 주제곡(Suno)이 완성되면 audio/bgm_*.wav 를 같은 이름으로 바꾸면 됩니다."""
import numpy as np, wave, os, sys
SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'audio')
rng = np.random.default_rng(3)

def midi(n): return 440.0 * 2 ** ((n - 69) / 12)

def save(name, x):
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = np.stack([x, x], 1)
    x = x / max(1e-6, np.abs(x).max()) * 0.85
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())

def env(n, a, r):
    e = np.ones(n); A = int(a * SR); R = int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A) ** 2
    if R: e[-R:] *= np.linspace(1, 0, R) ** 2
    return e

def pad(freqs, dur, bright=0.3, detune=0.15):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for d in (-detune, 0, detune):
            ff = f * 2 ** (d / 12)
            ph = rng.uniform(0, 6.28)
            s += np.sin(2 * np.pi * ff * t + ph) + bright * np.sin(4 * np.pi * ff * t + ph) * 0.5 + bright * 0.25 * np.sin(6 * np.pi * ff * t)
    return s / len(freqs)

def lowpass(x, a=0.02):
    y = np.zeros_like(x); acc = 0.0
    # 1-pole, vectorised in blocks
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)

def reverb(x, decay=2.5, mix=0.35):
    from scipy.signal import fftconvolve
    n = int(decay * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    L = fftconvolve(x, ir)[:len(x)]; R = fftconvolve(x, np.roll(ir, 397))[:len(x)]
    L /= np.abs(L).max() + 1e-9; R /= np.abs(R).max() + 1e-9
    dry = x / (np.abs(x).max() + 1e-9)
    return np.stack([dry * (1 - mix) + L * mix, dry * (1 - mix) + R * mix], 1)

def loopify(st, xf=2.0):
    n = int(xf * SR)
    head = st[:n].copy(); st = st[n:].copy()
    fade = np.linspace(0, 1, n)[:, None]
    st[-n:] = st[-n:] * (1 - fade) + head * fade
    return st

def pluck(f, dur=1.2):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 3.2)

def bell(f, dur=3.0):
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 2) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 4)) * np.exp(-t * 1.1)

def place(buf, snd, at, gain=1.0):
    i = int(at * SR); j = min(len(buf), i + len(snd))
    if j > i:
        buf[i:j] += snd[:j - i] * gain

# 대기: 어둡고 넓은 패드
D = 42
t = np.arange(int(D * SR)) / SR
p = pad([midi(45), midi(52), midi(57), midi(59), midi(64)], D, 0.2) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 14))
p = lowpass(p, 0.03)
for k in range(10):
    place(p, bell(midi(rng.choice([76, 79, 81, 83, 88])), 4) * 0.18, rng.uniform(0, D - 4))
save('bgm_idle', loopify(reverb(p, 3.5, 0.45)))

# 1막: 차가운 기계음 — 낮은 드론 + 일정한 신호음
D = 32
t = np.arange(int(D * SR)) / SR
p = pad([midi(38), midi(45), midi(50)], D, 0.5, 0.05) * 0.7
p = lowpass(p, 0.05)
tick = np.zeros_like(t)
for k in np.arange(0, D, 0.5):
    s = np.sin(2 * np.pi * 1760 * np.arange(int(0.03 * SR)) / SR) * np.exp(-np.arange(int(0.03 * SR)) / SR * 120)
    place(tick, s, k, 0.12 if (k * 2) % 4 else 0.22)
for k in np.arange(0, D, 4):
    place(tick, pluck(midi(74), 0.6) * 0.25, k)
    place(tick, pluck(midi(81), 0.6) * 0.2, k + 0.25)
save('bgm_act1', loopify(reverb(p + tick, 1.6, 0.25)))

# 2막: 따뜻한 코드 진행 + 아르페지오
D = 64
bpm = 84; beat = 60 / bpm
chords = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60, 64], [48, 52, 55, 59]]
buf = np.zeros(int(D * SR))
bar = beat * 4
for b in range(int(D / bar) + 1):
    ch = chords[b % 4]
    seg = pad([midi(n) for n in ch], bar + 1.5, 0.25, 0.1) * env(int((bar + 1.5) * SR), 0.6, 1.2) * 0.5
    place(buf, seg, b * bar)
    place(buf, pluck(midi(ch[0] - 12), 2.5) * 0.6, b * bar)
    for i in range(8):
        n = ch[(i * 2 + (i // 4)) % len(ch)] + 12
        place(buf, pluck(midi(n), 1.0) * 0.22, b * bar + i * beat / 2)
save('bgm_act2', loopify(reverb(lowpass(buf, 0.18), 2.6, 0.35)))

# 3막: 반짝이는 밤 — 지속음 + 종소리
D = 48
t = np.arange(int(D * SR)) / SR
p = pad([midi(41), midi(48), midi(55), midi(60), midi(64), midi(67)], D, 0.15, 0.12) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 20))
p = lowpass(p, 0.04)
for k in range(28):
    place(p, bell(midi(rng.choice([72, 76, 79, 84, 88, 91])), 4) * 0.16, rng.uniform(0, D - 4))
save('bgm_act3', loopify(reverb(p, 4.0, 0.5)))

# 효과음
def tone(f, d, dec=6):
    tt = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * f * tt) * np.exp(-tt * dec)
x = np.zeros(int(0.9 * SR)); place(x, tone(988, 0.35, 5), 0); place(x, tone(740, 0.5, 4), 0.18)
save('sfx_deviate', reverb(x, 0.8, 0.2))
x = np.zeros(int(1.6 * SR)); nz = rng.standard_normal(int(0.8 * SR)) * np.sin(np.linspace(0, np.pi, int(0.8 * SR))) ** 2
place(x, lowpass(nz, 0.05) * 3, 0); place(x, bell(midi(84), 1.2) * 0.5, 0.5)
save('sfx_card', reverb(x, 1.5, 0.3))
for side, pan in (('L', (1.0, 0.25)), ('R', (0.25, 1.0))):
    s = pluck(midi(79), 0.5) * 0.5
    save('sfx_turn_' + side, np.stack([s * pan[0], s * pan[1]], 1))
x = np.zeros(int(3 * SR))
for i, n in enumerate([72, 76, 79, 84]):
    place(x, bell(midi(n), 2.4) * 0.5, i * 0.09)
save('chime', reverb(x, 2.0, 0.35))
# 음성 자리(무음) — tools/make_voice.ps1 로 Windows 음성 합성
for v in ('v_start', 'v_deviate', 'v_noreroute', 'v_arrive'):
    if not os.path.exists(os.path.join(OUT, v + '.wav')) or '--force' in sys.argv:
        save(v, np.zeros(int(0.5 * SR)) + 1e-6)
print('audio ok')

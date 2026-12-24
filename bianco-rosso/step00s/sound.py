"""V10 sound made from the engine itself: every firing is a pressure pulse at its true crank angle (1-6-5-10-2-7-3-8-4-9; two rods share a pin in a 90 degree V, so the gaps are 90, 54, 90, 54 ... degrees, as in engine.py and the real 5.2), sent down its own bank's exhaust.
python sound.py out.wav rpm.json     rpm.json = [[second, rpm], ...]; rpm under 400 = starter only, not firing"""
import sys, json, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 48000; ORDER = [1, 6, 5, 10, 2, 7, 3, 8, 4, 9]
def bp(x, lo, hi, n=2): return sosfilt(butter(n, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, n=2): return sosfilt(butter(n, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, n=2): return sosfilt(butter(n, f, 'high', fs=SR, output='sos'), x)
def make(key, seed=7):
    g = np.random.default_rng(seed); key = np.array(key, float); N = int(key[-1, 0] * SR); t = np.arange(N) / SR
    rpm = np.interp(t, key[:, 0], key[:, 1]); rpm = lp(np.r_[np.full(SR, rpm[0]), rpm], 9, 1)[SR:]; rpm *= 1 + .004 * lp(g.standard_normal(N), 6, 1) * 60
    turn = np.cumsum(rpm / 60) / SR; load = np.clip(np.gradient(lp(rpm, 6, 1)) * SR / 9000, -.6, 1); amp = .50 + .38 * np.clip(rpm / 8500, 0, 1) + .35 * np.clip(load, 0, 1) - .22 * np.clip(-load, 0, 1)
    k = np.arange(int(turn[-1] * 5) + 1); at = np.interp((k // 2 * 144 + k % 2 * 90) / 360, turn, t); cyl = np.array([ORDER[i % 10] for i in k]); r = np.interp(at, t, rpm); fire = r > 400
    trim = 1 + .10 * g.standard_normal(11); wob = 1 + (.05 + .14 * np.exp(-r / 1500)) * g.standard_normal(len(k)); wob[(g.random(len(k)) < .05) & (r < 1500)] *= .35
    out = []
    for bank in (0, 1):
        x = np.zeros(N + SR)
        for i in np.where(fire & ((cyl > 5) == bool(bank)))[0]:
            w = max(.0009, .30 / (r[i] / 60) * .20); n = int(w * 4 * SR); s = at[i] * SR + (cyl[i] % 5) * 9.; j = int(s); u = (np.arange(n) - (s - j)) / SR / w; u = np.maximum(u, 0); x[j:j + n] += trim[cyl[i]] * wob[i] * np.interp(at[i], t, amp) * (u * np.exp(1 - u * 3.2) * 3.2 - .32 * u ** 2 * np.exp(2 - u * 2.2))
        x = x[:N] * 1.; d = int(SR * (.0061 + .0007 * bank)); b = np.zeros(d + 1); b[0] = 1; a = np.zeros(d + 1); a[0] = 1; a[d - 1:d + 1] = .27, .27                                  # pipe: reflection from the open end
        out.append(lfilter(b, a, x))
    L, R = out; m = L + R
    def tone(x):
        lev = np.sqrt(lp(x ** 2, 5, 1).clip(1e-9)); x = x / (lev / lev.max() + .03) ** .55; y = np.diff(x, prepend=0) * 9 + .35 * x; y = y + 1.0 * bp(y, 260, 620, 1) + .9 * bp(y, 900, 1900, 1) + .5 * bp(y, 2600, 4600, 1); return np.tanh(1.5 * y / (np.percentile(abs(y), 99.7) + 1e-9)) * np.clip(amp, 0, 1.2)
    env = lp(abs(m), 900, 1); env /= env.max() + 1e-9; hiss = np.clip(rpm / 5000, .12, 1) * bp(g.standard_normal(N), 700, 6500, 1) * env * .28 * np.clip(rpm / 6000, .08, 1)                       # gas noise follows the pulses
    ph = 2 * np.pi * turn; intake = (np.sin(5 * ph) + .55 * np.sin(2.5 * ph + 1) + .35 * np.sin(7.5 * ph + 2) + .25 * np.sin(10 * ph)) * np.clip((rpm - 2500) / 6000, 0, 1) * (.10 + .16 * np.clip(load, 0, 1))
    tick = bp(g.standard_normal(N), 2500, 7000, 1) * np.maximum(0, np.cos(10 * ph)) ** 24 * .022; chain = (np.sin(24 * ph) + .5 * np.sin(48 * ph)) * .010 * np.clip(rpm / 3000, .2, 1)
    s = (np.interp(t, key[:, 0], key[:, 1]) > 60) * (rpm < 420); s = lp(s.astype(float), 25, 1); starter = s * ((.10 * np.sin(ph * 5) + .08) * np.sin(2 * np.pi * np.cumsum(rpm * 1.9 + 80) / SR) + .05 * bp(g.standard_normal(N), 500, 2600, 1) * (1 + np.sin(ph * 5)))
    pops = np.zeros(N)                                                       # overrun crackle when the throttle shuts
    for i in np.where((g.random(N) < 16 / SR) & (load < -.18) & (rpm > 3000))[0]: n = min(1500, N - i); pops[i:i + n] += g.standard_normal(n) * np.exp(-np.arange(n) / 260) * g.uniform(.15, .5)
    pops = bp(pops, 180, 3200, 1); common = intake + tick + chain + starter + pops; st = np.stack([tone(L + .55 * R) + hiss, tone(L * .62 + .92 * R) + np.roll(hiss, 31)], 1) * .62 + common[:, None]
    n = int(.9 * SR); ir = g.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / .16)[:, None]; ir = np.stack([lp(ir[:, c], 3800) for c in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([fftconvolve(st[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
    y = st + .13 * wet; y = np.stack([lp(hp(y[:, c], 38), 11500) for c in (0, 1)], 1); f = np.minimum(1, np.minimum(t / .03, (t[-1] - t) / .35))[:, None]; y = np.tanh(y * f * 1.05); return y / abs(y).max() * .89, rpm
if __name__ == '__main__':
    from scipy.io import wavfile
    y, rpm = make(json.load(open(sys.argv[2]))); wavfile.write(sys.argv[1], SR, (y * 32767).astype(np.int16)); print('wrote', sys.argv[1], round(len(y) / SR, 2), 's, rms', y.std().round(3))

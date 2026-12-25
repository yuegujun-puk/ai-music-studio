"""Audio effects, mixing, loudness metering and mastering chain (numpy + scipy + optional numba)."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy import signal, ndimage

try:
    from numba import njit
except ImportError:  # pragma: no cover - fallback when numba missing
    def njit(*args, **kwargs):
        if len(args) == 1 and callable(args[0]):
            return args[0]
        return lambda f: f


SR_REF = 44100.0


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def lin_to_db(lin: float) -> float:
    return float(20.0 * np.log10(max(float(lin), 1e-12)))


def to_stereo(x: np.ndarray) -> np.ndarray:
    if x.ndim == 1:
        return np.column_stack([x, x]).astype(np.float64, copy=False)
    if x.shape[1] == 1:
        return np.repeat(x, 2, axis=1)
    return x


# ---------------- Biquad EQ (RBJ Audio EQ Cookbook) ----------------

def _biquad(kind, f0, gain_db=0.0, q=0.707, sr=SR_REF):
    f0 = float(np.clip(f0, 10.0, sr * 0.48))
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * f0 / sr
    cw = np.cos(w0)
    sw = np.sin(w0)
    alpha = sw / (2.0 * max(q, 0.05))
    kind = kind.lower()
    if kind == "peaking" or kind == "peak":
        b = [1 + alpha * A, -2 * cw, 1 - alpha * A]
        a = [1 + alpha / A, -2 * cw, 1 - alpha / A]
    elif kind == "lowshelf":
        s = math.sqrt(max(A, 1e-4)) / max(q, 0.1)
        two_s_alpha = 2 * math.sqrt(A) * alpha * s
        b0 = A * ((A + 1) - (A - 1) * cw + two_s_alpha)
        b1 = 2 * A * ((A - 1) - (A + 1) * cw)
        b2 = A * ((A + 1) - (A - 1) * cw - two_s_alpha)
        a0 = (A + 1) + (A - 1) * cw + two_s_alpha
        a1 = -2 * ((A - 1) + (A + 1) * cw)
        a2 = (A + 1) + (A - 1) * cw - two_s_alpha
        b, a = [b0, b1, b2], [a0, a1, a2]
    elif kind == "highshelf":
        s = math.sqrt(max(A, 1e-4)) / max(q, 0.1)
        two_s_alpha = 2 * math.sqrt(A) * alpha * s
        b0 = A * ((A + 1) + (A - 1) * cw + two_s_alpha)
        b1 = -2 * A * ((A - 1) + (A + 1) * cw)
        b2 = A * ((A + 1) + (A - 1) * cw - two_s_alpha)
        a0 = (A + 1) - (A - 1) * cw + two_s_alpha
        a1 = 2 * ((A - 1) - (A + 1) * cw)
        a2 = (A + 1) - (A - 1) * cw - two_s_alpha
        b, a = [b0, b1, b2], [a0, a1, a2]
    elif kind == "highpass" or kind == "hpf":
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    elif kind == "lowpass" or kind == "lpf":
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    else:
        raise ValueError(f"Unknown biquad type '{kind}'")
    b = np.asarray(b, dtype=np.float64) / a[0]
    a = np.asarray(a, dtype=np.float64) / a[0]
    return b, a


def apply_biquad(x: np.ndarray, b, a) -> np.ndarray:
    x = to_stereo(x)
    out = np.empty_like(x)
    out[:, 0] = signal.lfilter(b, a, x[:, 0])
    out[:, 1] = signal.lfilter(b, a, x[:, 1])
    return out


def apply_eq(x: np.ndarray, eq: dict | list | None, sr: int = 44100) -> np.ndarray:
    if not eq:
        return to_stereo(x).astype(np.float64, copy=False)
    y = to_stereo(x).astype(np.float64, copy=True)
    ops = []
    if isinstance(eq, list):
        for e in eq:
            ops.append((e.get("type", "peaking"), e.get("freq", 1000), e.get("gain_db", e.get("gain", 0)), e.get("q", 0.707)))
    else:
        if eq.get("low_cut", 0):
            ops.append(("highpass", eq["low_cut"], 0, eq.get("low_cut_q", 0.707)))
        if eq.get("high_cut", 0):
            ops.append(("lowpass", eq["high_cut"], 0, eq.get("high_cut_q", 0.707)))
        bands = [
            ("bass", "lowshelf", 120.0, 0.85), ("bass_freq", None, None, None),
            ("mid", "peaking", 1000.0, 0.9), ("lowmid", "peaking", 350.0, 1.0),
            ("high", "highshelf", 6000.0, 0.75), ("presence", "peaking", 3200.0, 1.0),
            ("air", "highshelf", 10500.0, 0.7),
        ]
        handled = set()
        for key, kind, default_f, default_q in bands:
            if key in handled or kind is None or key not in eq or not eq[key]:
                continue
            handled.add(key)
            freq = default_f
            q = default_q
            if key == "bass" and "bass_freq" in eq:
                freq = eq["bass_freq"]
            ops.append((kind, freq, float(eq[key]), q))
        if "bass_freq" in eq and "bass_freq" not in handled and "bass" not in eq:
            ops.append(("lowshelf", float(eq["bass_freq"]), 2.0, 0.85))
    for kind, f0, gain, q in ops:
        b, a = _biquad(kind, f0, gain or 0.0, q, sr)
        y = apply_biquad(y, b, a)
    return y


# ---------------- Cabinet IR & Amp modeling ----------------

_CAB_POINTS = {
    "4x12": [(20, -38), (65, -8), (105, 0), (220, -2), (400, -4.5), (800, -1), (1600, -2.5), (2700, 3.5), (4200, -1), (5800, -12), (8000, -28), (14000, -50)],
    "4x12_tight": [(20, -45), (90, -5), (140, 1), (300, -3), (700, -4), (1800, 1), (3100, 4), (4800, -4), (6500, -16), (9000, -34), (14000, -50)],
    "2x12": [(20, -35), (80, -3), (120, 1), (350, -2), (1200, 0.5), (3200, 4.5), (5000, -5), (6800, -15), (10000, -34), (14000, -50)],
    "1x12_jazz": [(20, -38), (90, -2), (200, -1), (700, -2), (1800, -3), (3000, -8), (4800, -22), (8000, -48)],
    "1x15_bass": [(20, -12), (45, 2), (80, 1), (180, -1), (450, -5), (1100, -3), (2200, -10), (4500, -24), (9000, -45)],
}


@lru_cache(maxsize=32)
def cab_ir(model: str, sr: int = 44100, variant: int = 0) -> np.ndarray:
    pts = _CAB_POINTS.get(model, _CAB_POINTS["4x12"])
    n = int(sr * 0.09)
    nfft = 8192
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    mags_db = np.interp(np.log10(np.maximum(freqs, 20.0)), np.log10([p[0] for p in pts]), [p[1] for p in pts])
    mags = 10.0 ** (mags_db / 20.0)
    # Minimum-phase impulse response from magnitude spectrum via cepstral folding
    nfft = 8192
    half = nfft // 2
    mags_1s = 10.0 ** (mags_db / 20.0)
    full_logmag = np.empty(nfft)
    full_logmag[:half + 1] = np.log(np.maximum(mags_1s, 1e-9))
    full_logmag[half + 1:] = full_logmag[1:half][::-1]
    cep = np.fft.ifft(full_logmag).real
    folded = np.zeros(nfft)
    folded[0] = cep[0]
    folded[1:half] = 2.0 * cep[1:half]
    folded[half] = cep[half]
    min_ir_full = np.fft.ifft(np.exp(np.fft.fft(folded))).real
    ir = min_ir_full[:n].copy()
    rng = np.random.default_rng(1234 + variant)
    ir[:3] *= np.linspace(0.5, 1.0, 3)
    ir[-64:] *= np.linspace(1.0, 0.0, 64)
    for delay_ms, g in [(3.7 + variant * 1.3, 0.05), (8.9 + variant * 0.7, 0.03), (14.3, 0.018)]:
        idx = int(delay_ms * sr / 1000)
        if idx < len(ir):
            w = min(100, len(ir) - idx)
            ir[idx:idx + w] += rng.normal(0, 1, w) * g * np.exp(-np.arange(w) / 20.0)
    ir /= math.sqrt(np.sum(ir ** 2) + 1e-12)
    return ir


@njit(cache=True)
def _waveshape_loop(x, drive, threshold, asym, drive_gain):
    out = np.empty_like(x)
    norm = math.tanh(drive * threshold)
    for i in range(x.shape[0]):
        for c in range(x.shape[1]):
            v = x[i, c] * drive + asym
            # Asymmetric diode-clip + tanh stage
            if v >= 0.0:
                y = math.tanh(v)
            else:
                y = math.tanh(v * 1.18) * 0.88
            y = y / norm
            dry = x[i, c] * 0.85
            out[i, c] = (y * drive_gain + dry * (1.0 - min(1.0, drive_gain * 0.45)))
    return out


def amp_process(x: np.ndarray, amp_cfg: dict | None, sr: int = 44100) -> np.ndarray:
    if not amp_cfg:
        return to_stereo(x).astype(np.float64)
    y = to_stereo(x).astype(np.float64)
    # Tighten input into preamp: highpass + slight mid focus
    y = apply_eq(y, {"low_cut": amp_cfg.get("bass_cut", 90)}, sr)
    # Input overdrive shaping on 2x oversampled signal to reduce aliasing
    up = signal.resample_poly(y, 2, 1, axis=0)
    shaped = _waveshape_loop(up, float(amp_cfg.get("drive", 5.0)), float(amp_cfg.get("threshold", 0.5)),
                             float(amp_cfg.get("asym", 0.1)), float(amp_cfg.get("drive_gain", 0.8)))
    y = signal.resample_poly(shaped, 1, 2, axis=0)[:len(y)]
    # Cabinet convolution: slightly different IRs per speaker side
    cab = amp_cfg.get("cab", "4x12")
    ir_l = cab_ir(cab, sr, 0)
    ir_r = cab_ir(cab, sr, 1)
    y_l = signal.fftconvolve(y[:, 0], ir_l, mode="full")[:len(y)]
    y_r = signal.fftconvolve(y[:, 1], ir_r, mode="full")[:len(y)]
    out = np.column_stack([y_l, y_r])
    hc = amp_cfg.get("high_cut", 6200)
    b, a = _biquad("lowpass", hc, 0, 0.65, sr)
    out = apply_biquad(out, b, a)
    # Gentle presence restoration
    out = apply_eq(out, {"presence": 1.5, "high_cut": hc}, sr)
    return out * float(amp_cfg.get("post_gain", 0.4)) * 3.0


# ---------------- Modulation: chorus, flanger, vibrato ----------------

@njit(cache=True)
def _chorus_loop(x, rate, base_delay, depth_samples, mix, sr):
    n, ch = x.shape
    out = np.empty_like(x)
    max_d = int(base_delay + depth_samples + 64)
    buf = np.zeros((max_d, ch))
    w = 0
    phase_l = 0.0
    phase_r = 1.57
    dphase = 2.0 * math.pi * rate / sr
    two_pi = 2.0 * math.pi
    for i in range(n):
        mod_l = math.sin(phase_l)
        mod_r = math.sin(phase_r)
        dl = base_delay + depth_samples * (0.5 + 0.5 * mod_l)
        dr = base_delay + depth_samples * (0.5 + 0.5 * mod_r)
        idx_l = w - dl
        while idx_l < 0:
            idx_l += max_d
        i0 = int(math.floor(idx_l))
        frac = idx_l - i0
        i1 = (i0 + 1) % max_d
        yl = buf[i0, 0] * (1.0 - frac) + buf[i1, 0] * frac
        idx_r = w - dr
        while idx_r < 0:
            idx_r += max_d
        j0 = int(math.floor(idx_r))
        j1 = (j0 + 1) % max_d
        fr = idx_r - j0
        yr = buf[j0, 1] * (1.0 - fr) + buf[j1, 1] * fr
        for c in range(ch):
            buf[w, c] = x[i, c]
        out[i, 0] = x[i, 0] * (1.0 - mix * 0.5) + yl * (mix * 0.75)
        out[i, 1] = x[i, 1] * (1.0 - mix * 0.5) + yr * (mix * 0.75)
        w = (w + 1) % max_d
        phase_l = (phase_l + dphase) % two_pi
        phase_r = (phase_r + dphase) % two_pi
    return out


def chorus(x: np.ndarray, rate: float = 0.8, depth_ms: float = 5.0, mix: float = 0.3, sr: int = 44100, base_ms: float = 14.0) -> np.ndarray:
    y = to_stereo(x).astype(np.float64)
    return _chorus_loop(np.ascontiguousarray(y), float(rate), base_ms * sr / 1000.0, depth_ms * sr / 1000.0, float(mix), float(sr))


# ---------------- Ping-pong / stereo delay with damped feedback ----------------

@njit(cache=True)
def _delay_loop(x, delay_samples, feedback, cross, damp_alpha, lp_state, sr):
    n, ch = x.shape
    out = np.empty_like(x)
    d = max(16, int(delay_samples))
    buf_l = np.zeros(d)
    buf_r = np.zeros(d)
    idx = 0
    fl, fr = float(lp_state[0]), float(lp_state[1])
    for i in range(n):
        ol = buf_l[idx]
        orr = buf_r[idx]
        fl = fl + damp_alpha * (ol - fl)
        fr = fr + damp_alpha * (orr - fr)
        in_l = x[i, 0]
        in_r = x[i, 1]
        buf_l[idx] = in_l + fl * feedback * (1.0 - cross) + fr * feedback * cross
        buf_r[idx] = in_r + fr * feedback * (1.0 - cross) + fl * feedback * cross
        out[i, 0] = ol
        out[i, 1] = orr
        idx += 1
        if idx >= d:
            idx = 0
    lp_state[0] = fl
    lp_state[1] = fr
    return out


def delay_send(x: np.ndarray, time_sec: float, feedback: float = 0.38, sr: int = 44100,
               pingpong: bool = True, lowpass_hz: float = 3200.0, highpass_hz: float = 140.0) -> np.ndarray:
    y = to_stereo(x).astype(np.float64)
    d = max(16, int(round(time_sec * sr)))
    alpha = math.exp(-2.0 * math.pi * min(lowpass_hz, sr * 0.45) / sr)
    alpha = 1.0 - alpha
    wet = _delay_loop(y, float(d), float(min(0.92, max(0.0, feedback))), 1.0 if pingpong else 0.0, float(alpha), np.array([0.0, 0.0]), float(sr))
    if highpass_hz > 0:
        wet = apply_eq(wet, {"low_cut": highpass_hz}, sr)
    return wet


# ---------------- Freeverb-style stereo algorithmic reverb ----------------

_COMB_L = (1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617)
_COMB_R = (1139, 1211, 1300, 1379, 1445, 1514, 1580, 1640)
_AP_L = (556, 441, 341, 225)
_AP_R = (579, 464, 364, 248)


@njit(cache=True)
def _reverb_core(x, comb_lens, ap_lens, feedback, damp):
    n = x.shape[0]
    out = np.zeros((n, 2))
    max_comb = 2048
    comb_buf = np.zeros((2, 8, max_comb))
    comb_idx = np.zeros((2, 8), dtype=np.int64)
    comb_store = np.zeros((2, 8))
    ap_buf = np.zeros((2, 4, 1024))
    ap_idx = np.zeros((2, 4), dtype=np.int64)
    comb_scale = 1.0 / 8.0
    for i in range(n):
        in_mono = (x[i, 0] + x[i, 1]) * 0.5 * 0.035
        for c in range(2):
            csum = 0.0
            for k in range(8):
                idx = comb_idx[c, k]
                buf = comb_buf[c, k]
                y = buf[idx]
                store = y * (1.0 - damp) + comb_store[c, k] * damp
                comb_store[c, k] = store
                buf[idx] = in_mono + store * feedback
                nidx = idx + 1
                if nidx >= comb_lens[c, k]:
                    nidx = 0
                comb_idx[c, k] = nidx
                csum += y * comb_scale
            # 4 series allpass diffusers
            sig = csum
            for k in range(4):
                idx = ap_idx[c, k]
                buf = ap_buf[c, k]
                bo = buf[idx]
                out_v = -sig + bo
                buf[idx] = sig + bo * 0.5
                nidx = idx + 1
                if nidx >= ap_lens[c, k]:
                    nidx = 0
                ap_idx[c, k] = nidx
                sig = out_v
            out[i, c] = sig
    return out


def reverb_send(x: np.ndarray, room_size: float = 0.78, damping: float = 0.32, predelay_ms: float = 22.0,
                decay_scale: float | None = None, sr: int = 44100) -> np.ndarray:
    """Wet-only stereo reverb for send/return architecture."""
    y = to_stereo(x).astype(np.float64)
    # Scale comb lengths slightly with sample rate
    sr_scale = sr / 44100.0
    scale = 1.0 + (float(room_size) - 0.7) * 0.45
    cl = np.zeros((2, 8), dtype=np.int64)
    for k in range(8):
        cl[0, k] = max(32, int(round(_COMB_L[k] * sr_scale * scale)))
        cl[1, k] = max(32, int(round(_COMB_R[k] * sr_scale * scale)))
    al = np.zeros((2, 4), dtype=np.int64)
    for k in range(4):
        al[0, k] = max(16, int(round(_AP_L[k] * sr_scale)))
        al[1, k] = max(16, int(round(_AP_R[k] * sr_scale)))
    # Extend arrays to >= max length for static allocation (pad extra room)
    feedback = float(np.clip(0.72 + room_size * 0.26, 0.6, 0.965) if decay_scale is None else decay_scale)
    pd = int(predelay_ms * sr / 1000.0)
    wet = _reverb_core(y, cl, al, feedback, float(damping))
    if pd > 0:
        wet = np.vstack([np.zeros((pd, 2)), wet])[:len(wet)]
    wet = apply_eq(wet, {"low_cut": 120, "high_cut": 8500, "high": -1.5}, sr)
    return wet


# ---------------- Compressor & Limiter ----------------

@njit(cache=True)
def _compress_loop(x, key, thresh_lin, ratio, atk_c, rel_c, makeup):
    n = x.shape[0]
    out = np.empty_like(x)
    env = 0.0
    gain_sm = 1.0
    for i in range(n):
        k_l = abs(key[i, 0])
        k_r = abs(key[i, 1])
        det = k_l if k_l > k_r else k_r
        if det > env:
            env = atk_c * env + (1.0 - atk_c) * det
        else:
            env = rel_c * env + (1.0 - rel_c) * det
        gain_target = 1.0
        if env > thresh_lin and env > 1e-9:
            gr_db = (20.0 * math.log10(env) - 20.0 * math.log10(thresh_lin)) * (1.0 - 1.0 / ratio)
            gain_target = 10.0 ** (-gr_db / 20.0)
        gain_sm = 0.995 * gain_sm + 0.005 * gain_target
        out[i, 0] = x[i, 0] * gain_sm * makeup
        out[i, 1] = x[i, 1] * gain_sm * makeup
    return out


def compress(x: np.ndarray, threshold_db: float = -18.0, ratio: float = 3.0, attack_ms: float = 10.0,
             release_ms: float = 140.0, makeup_db: float = 0.0, sr: int = 44100,
             sidechain_signal: np.ndarray | None = None, mix: float = 1.0) -> np.ndarray:
    y = to_stereo(x).astype(np.float64)
    key = to_stereo(sidechain_signal) if sidechain_signal is not None else y
    atk_c = math.exp(-1.0 / max(1e-4, attack_ms * 0.001 * sr))
    rel_c = math.exp(-1.0 / max(1e-4, release_ms * 0.001 * sr))
    wet = _compress_loop(y, key, db_to_lin(threshold_db), float(ratio), atk_c, rel_c, db_to_lin(makeup_db))
    return y * (1.0 - mix) + wet * mix


@njit(cache=True)
def _limiter_smooth(peaks_win, sr, ceiling, release_ms):
    n = len(peaks_win)
    out = np.empty(n)
    g = 1.0
    rel_c = math.exp(-1.0 / (release_ms * 0.001 * sr))
    atk_c = math.exp(-1.0 / (0.0005 * sr))
    for i in range(n):
        target = ceiling / peaks_win[i] if peaks_win[i] > ceiling else 1.0
        if target < g:
            g = atk_c * g + (1.0 - atk_c) * target
            if g < target:
                g = target
        else:
            g = rel_c * g + (1.0 - rel_c) * target
        out[i] = g
    return out


def limit(x: np.ndarray, ceiling_db: float = -1.0, sr: int = 44100) -> np.ndarray:
    y = to_stereo(x).astype(np.float64)
    ceiling = db_to_lin(ceiling_db)
    peaks = np.maximum(np.abs(y[:, 0]), np.abs(y[:, 1]))
    la = max(3, int(sr * 0.003))
    # Lookahead window: max over [i - la, i + la] so gain starts pulling down before transients hit
    peaks_win = ndimage.maximum_filter1d(peaks, size=2 * la + 1, mode="nearest")
    target = np.minimum(1.0, ceiling / np.maximum(peaks_win, 1e-12))
    # Hold/release: forward minimum over release window keeps gain reduced across successive peaks
    rel_n = max(4, int(sr * 0.045))
    rev = target[::-1]
    g_hold = ndimage.minimum_filter1d(rev, size=rel_n, mode="nearest")[::-1]
    g = ndimage.gaussian_filter1d(g_hold, sigma=sr * 0.0012, mode="nearest")
    g = np.minimum(g, target)
    out = y * g[:, None]
    # Final hard safety clamp (rare intersample residual only)
    return np.clip(out, -ceiling, ceiling)


# ---------------- ITU-R BS.1770-4 Integrated Loudness & True Peak ----------------

def lufs_integrated(x: np.ndarray, sr: int = 44100) -> float:
    y = to_stereo(x).astype(np.float64)
    if sr != 48000:
        g = math.gcd(int(sr), 48000)
        y = signal.resample_poly(y, 48000 // g, sr // g, axis=0)
        sr = 48000
    b1 = np.array([1.53512485958697, -2.69169618940638, 1.19839281085285])
    a1 = np.array([1.0, -1.69065929318241, 0.73248077421585])
    b2 = np.array([1.0, -2.0, 1.0])
    a2 = np.array([1.0, -1.99004745483398, 0.99007225036621])
    k = np.zeros_like(y)
    for c in range(2):
        t = signal.lfilter(b1, a1, y[:, c])
        k[:, c] = signal.lfilter(b2, a2, t)
    block = int(0.400 * sr)
    step = int(0.100 * sr)
    if len(k) < block:
        power = float(np.mean(k ** 2)) if len(k) else 0.0
        return -0.691 + 10.0 * np.log10(max(power, 1e-12))
    powers = []
    for start in range(0, len(k) - block + 1, step):
        seg = k[start:start + block]
        powers.append(float(np.mean(seg ** 2)))
    p = np.asarray(powers)
    loudness_blocks = -0.691 + 10.0 * np.log10(np.maximum(p, 1e-15))
    gated_abs = p[loudness_blocks > -70.0]
    if len(gated_abs) == 0:
        return -70.0
    rel_gate = -0.691 + 10.0 * np.log10(np.mean(gated_abs)) - 10.0
    gated_rel = p[(loudness_blocks > -70.0) & (loudness_blocks > rel_gate)]
    mean_p = float(np.mean(gated_rel if len(gated_rel) else gated_abs))
    return float(-0.691 + 10.0 * np.log10(max(mean_p, 1e-15)))


def true_peak_db(x: np.ndarray, sr: int = 44100) -> float:
    y = to_stereo(x)
    up = signal.resample_poly(y, 4, 1, axis=0)
    pk = float(np.max(np.abs(up))) if up.size else 0.0
    return lin_to_db(pk)


# ---------------- Sidechain ducking from beat grid / kick triggers ----------------

def kick_duck_curve(n_samples: int, kick_seconds: list[float], sr: int, depth_db: float = 5.0,
                    attack_ms: float = 8.0, hold_ms: float = 45.0, release_ms: float = 240.0) -> np.ndarray:
    env = np.ones(n_samples)
    if not kick_seconds or depth_db <= 0:
        return env
    min_gain = db_to_lin(-abs(depth_db))
    span = int((attack_ms + hold_ms + release_ms * 4.5) * 0.001 * sr)
    atk_n = max(1, int(attack_ms * 0.001 * sr))
    hold_end = atk_n + int(hold_ms * 0.001 * sr)
    idx = np.arange(-atk_n, span)
    seg = np.ones_like(idx, dtype=np.float64)
    m_atk = (idx >= -atk_n) & (idx < atk_n)
    u_atk = (idx[m_atk] + atk_n) / float(atk_n)
    seg[m_atk] = 1.0 - (1.0 - min_gain) * u_atk
    m_hold = (idx >= atk_n) & (idx < hold_end)
    seg[m_hold] = min_gain
    m_rel = idx >= hold_end
    u_rel = (idx[m_rel] - hold_end) / (release_ms * 0.001 * sr)
    seg[m_rel] = 1.0 - (1.0 - min_gain) * np.exp(-np.maximum(0.0, u_rel) * 3.0)
    for t in kick_seconds:
        s0 = int(round(t * sr))
        start = max(0, s0 - atk_n)
        end = min(n_samples, s0 - atk_n + len(seg))
        if end > start:
            seg_start = start - (s0 - atk_n)
            env[start:end] = np.minimum(env[start:end], seg[seg_start:seg_start + (end - start)])
    return env


# ---------------- Stereo width, vinyl, lo-fi tape, utility ----------------

def stereo_width(x: np.ndarray, width: float = 1.0) -> np.ndarray:
    y = to_stereo(x)
    mid = (y[:, 0] + y[:, 1]) * 0.5
    side = (y[:, 0] - y[:, 1]) * 0.5 * width
    return np.column_stack([mid + side, mid - side])


def vinyl_texture(x: np.ndarray, amount: float = 0.2, sr: int = 44100, seed: int = 7) -> np.ndarray:
    if amount <= 0:
        return to_stereo(x)
    y = to_stereo(x)
    rng = np.random.default_rng(seed)
    n = len(y)
    # Crackles + dust impulses
    n_imp = int(n / sr * 38 * amount)
    crack = np.zeros(n)
    positions = rng.integers(0, max(1, n - 64), size=n_imp)
    for p in positions:
        ln = int(rng.integers(8, 50))
        amp = rng.normal(0, 0.06 * amount)
        crack[p:p + ln] += amp * np.exp(-np.arange(ln) / (ln * 0.25))
    # High-shelf-like hiss via difference of filtered noise
    hiss = rng.normal(0, 0.00045 * amount, n)
    hiss_hp = signal.lfilter([1, -1], [1, -0.6], hiss)
    crack_st = np.column_stack([crack, np.roll(crack, 17)])
    hiss_st = np.column_stack([hiss_hp, np.roll(hiss_hp, 53)])
    return y + crack_st + hiss_st


def tape_wow(x: np.ndarray, depth_ms: float = 0.8, rate_hz: float = 0.55, sr: int = 44100) -> np.ndarray:
    y = to_stereo(x).astype(np.float64)
    n = len(y)
    t = np.arange(n) / sr
    mod = (depth_ms * 0.001 * sr) * (np.sin(2 * np.pi * rate_hz * t) + 0.35 * np.sin(2 * np.pi * 4.1 * rate_hz * t))
    base = 6.0 * sr / 1000.0
    pos_l = np.arange(n) - (base + mod)
    pos_r = np.arange(n) - (base + mod * 0.85)
    out = np.empty_like(y)
    out[:, 0] = np.interp(pos_l, np.arange(n), y[:, 0])
    out[:, 1] = np.interp(pos_r, np.arange(n), y[:, 1])
    return out


def fades(x: np.ndarray, fade_in: float = 0.02, fade_out: float = 2.0, sr: int = 44100) -> np.ndarray:
    y = to_stereo(x)
    n = len(y)
    fi = min(n, max(0, int(fade_in * sr)))
    fo = min(n, max(0, int(fade_out * sr)))
    if fi > 1:
        curve = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fi))
        y[:fi] *= curve[:, None]
    if fo > 1:
        curve = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))
        y[-fo:] *= curve[:, None]
    return y

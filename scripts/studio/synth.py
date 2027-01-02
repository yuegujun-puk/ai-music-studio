"""Built-in physical modeling and analog-style synthesizers (runs without SoundFont)."""
from __future__ import annotations

import math

import numpy as np

try:
    from numba import njit
except ImportError:  # pragma: no cover
    def njit(*args, **kwargs):
        if len(args) == 1 and callable(args[0]):
            return args[0]
        return lambda f: f


def midi_to_freq(m: float) -> float:
    return 440.0 * (2.0 ** ((float(m) - 69.0) / 12.0))


@njit(cache=True)
def _ks_render(sr, freq, n_total, gate_n, bright, t60_sustain, pick_pos, pluck_time_s,
               bend_semis, bend_portion, vib_depth, vib_hz, palm_mute, seed_val):
    min_f = max(18.0, freq * 0.45)
    size = int(sr / min_f) + 256
    buf = np.zeros(size)
    np.random.seed(seed_val)
    alpha = 0.18 + 0.78 * bright
    prev = 0.0
    init_len = int(min(size - 2, max(16, sr / freq * 2.0)))
    exc = np.zeros(init_len)
    for i in range(init_len):
        wn = np.random.random() * 2.0 - 1.0
        prev = prev + alpha * (wn - prev)
        exc[i] = prev
    pdelay = max(1, int((sr / freq) * pick_pos))
    if pdelay < init_len:
        for i in range(init_len - 1, pdelay - 1, -1):
            exc[i] -= 0.85 * exc[i - pdelay]
    atk_n = max(1, int(pluck_time_s * sr))
    for i in range(min(init_len, atk_n)):
        exc[i] *= i / atk_n
    for i in range(init_len):
        buf[i] = exc[i]

    out = np.zeros(n_total)
    base_L = sr / freq
    max_delay = float(size - 4)
    w = init_len % size
    two_pi = 2.0 * math.pi
    # Per-sample loop gain derived from T60 in seconds
    t60_eff = 0.12 if palm_mute else max(0.4, t60_sustain)
    g_sustain = math.exp(-6.907755 / (t60_eff * sr))
    rel_tau_sec = 0.11 if palm_mute else 0.28
    g_release = math.exp(-1.0 / (rel_tau_sec * sr))
    # High-frequency damping inside loop (higher lp_weight = warmer/darker)
    lp_weight = 0.5 - 0.32 * bright
    prev_s = 0.0
    for n in range(n_total):
        t = n / sr
        b = 0.0
        if bend_semis != 0.0:
            bt = t / max(1e-4, (gate_n / sr) * bend_portion)
            b = bend_semis * min(1.0, max(0.0, bt))
        if t > 0.22 and vib_depth > 0.0:
            ramp = min(1.0, (t - 0.22) / 0.35)
            b += 12.0 * vib_depth * ramp * math.sin(two_pi * vib_hz * t)
        L = base_L / (2.0 ** (b / 12.0))
        if L < 2.5:
            L = 2.5
        if L > max_delay:
            L = max_delay
        rpos = float(w) - L
        while rpos < 0.0:
            rpos += size
        i0 = int(math.floor(rpos))
        frac = rpos - i0
        i1 = (i0 + 1) % size
        s0 = buf[i0 % size]
        s1 = buf[i1]
        read_v = s0 * (1.0 - frac) + s1 * frac
        # Fractional-delay compensating averaging filter (avoids pitch flattening from linear interp)
        filt_v = prev_s + (1.0 - lp_weight) * (read_v - prev_s)
        prev_s = filt_v
        gain = g_sustain if n < gate_n else g_release
        new_v = filt_v * gain
        buf[w] = new_v
        out[n] = read_v
        w += 1
        if w >= size:
            w = 0
    mx = 1e-9
    for n in range(n_total):
        av = abs(out[n])
        if av > mx:
            mx = av
    for n in range(n_total):
        out[n] *= 0.6 / mx
    return out


@njit(cache=True)
def _svf_sr(x, cutoff, q, mode_code, sr):
    # TPT (Zavalishin) state-variable filter; mode_code: 0=LP, 1=BP, 2=HP
    n = len(x)
    out = np.empty(n)
    ic1 = 0.0
    ic2 = 0.0
    k = 1.0 / max(0.4, q)
    pi_val = 3.141592653589793
    for i in range(n):
        fc = cutoff[i]
        if fc < 20.0:
            fc = 20.0
        max_f = sr * 0.46
        if fc > max_f:
            fc = max_f
        g = math.tan(pi_val * fc / sr)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode_code == 0:
            out[i] = v2
        elif mode_code == 1:
            out[i] = v1
        else:
            out[i] = x[i] - k * v1 - v2
    return out


# ---------------- Waveforms ----------------

def _saw(phase):
    return 2.0 * (phase - np.floor(phase + 0.5))


def _pulse(phase, width=0.5):
    return np.where((phase % 1.0) < width, 1.0, -1.0)


def _soft_gate(t, gate_dur, attack=0.01, release=0.18):
    env = np.ones_like(t)
    if attack > 0:
        m = t < attack
        env[m] = (0.5 - 0.5 * np.cos(np.pi * t[m] / attack))
    rel_n = t > gate_dur
    env[rel_n] *= np.exp(-(t[rel_n] - gate_dur) / max(0.01, release * 0.3))
    return env


def _vel_curve(vel: float) -> float:
    v = float(np.clip(vel, 0.02, 1.0))
    return v ** 1.35


# ---------------- Tonal synth voices ----------------

def synth_note(model: str, pitch: int, dur_sec: float, vel: float = 0.8, sr: int = 44100, note: dict | None = None) -> np.ndarray:
    """Render one synthesized note. Returns mono 1D or stereo (N, 2) float64 array (includes release tail)."""
    note = note or {}
    art = note.get("articulation") or ("palm_mute" if note.get("palm_mute") else None)
    palm = art in ("mute", "palm_mute", "pm")
    f = midi_to_freq(pitch)
    v = _vel_curve(vel)
    rng = np.random.default_rng((int(pitch) * 7919 + int(dur_sec * 1000)) % 999999 + 17)

    # --- Karplus-Strong plucked instruments ---
    ks_models = {
        "guitar_nylon": dict(bright=0.34, damping=0.9935, pick_pos=0.28, pluck_ms=5.0, rel=0.28),
        "guitar_steel": dict(bright=0.64, damping=0.996, pick_pos=0.2, pluck_ms=1.6, rel=0.32),
        "guitar_jazz": dict(bright=0.26, damping=0.995, pick_pos=0.34, pluck_ms=3.5, rel=0.3),
        "guitar_clean": dict(bright=0.52, damping=0.9955, pick_pos=0.24, pluck_ms=2.0, rel=0.3),
        "guitar_muted": dict(bright=0.4, damping=0.99, pick_pos=0.22, pluck_ms=1.5, rel=0.12),
        "guitar_funk": dict(bright=0.68, damping=0.992, pick_pos=0.18, pluck_ms=1.2, rel=0.1),
        "guitar_drive": dict(bright=0.72, damping=0.9965, pick_pos=0.22, pluck_ms=1.4, rel=0.32),
        "guitar_lead": dict(bright=0.66, damping=0.9972, pick_pos=0.26, pluck_ms=2.5, rel=0.5),
        "harp": dict(bright=0.58, damping=0.9965, pick_pos=0.25, pluck_ms=1.5, rel=0.6),
    }
    if model in ks_models:
        cfg = ks_models[model]
        gate = dur_sec if not palm else min(dur_sec, 0.13)
        tail = 0.08 if palm else (cfg["rel"] + dur_sec * 0.4)
        n_tot = int((gate + tail) * sr)
        if n_tot < 256:
            n_tot = 256
        base_t60 = {  # acoustic-like sustain times in seconds
            "guitar_nylon": 3.2, "guitar_steel": 3.6, "guitar_jazz": 3.8, "guitar_clean": 4.2,
            "guitar_muted": 0.7, "guitar_funk": 0.9, "guitar_drive": 5.0, "guitar_lead": 6.5, "harp": 4.5,
        }.get(model, 3.5)
        t60 = base_t60 * (0.65 + 0.5 * vel)
        vib = note.get("vibrato")
        if vib is None:
            # Leads get tasteful automatic vibrato on sustained notes
            vib = (0.35 if model in ("guitar_lead", "guitar_drive") and dur_sec >= 0.45 else 0.0)
        bend = float(note.get("bend", 0.0))
        portion = float(note.get("bend_portion", 0.35))
        if "slide_to" in note:
            try:
                from .theory import note_to_midi
                target = note_to_midi(note["slide_to"])
            except ImportError:
                target = int(note["slide_to"])
            bend = float(target - pitch)
            portion = float(note.get("slide_portion", 0.55))
        out = _ks_render(float(sr), float(f), int(n_tot), int(gate * sr),
                         float(cfg["bright"]), float(t60), float(cfg["pick_pos"]),
                         float(cfg["pluck_ms"] / 1000.0), float(bend), float(portion),
                         float(vib) * 0.016, 5.3, bool(palm), int(rng.integers(1, 999999)))
        # Add pick noise attack and slight body warmth
        n_pick = min(len(out), int(sr * 0.006))
        out[:n_pick] += rng.normal(0, 0.18 * v, n_pick) * np.exp(-np.arange(n_pick) / (sr * 0.0018))
        # Soft pick velocity scaling: KS normalized peak, scale with velocity
        out *= (0.45 + 0.55 * v)
        # Low frequency body warmth (avoid harsh thin strings before amp)
        return out

    if model in ("pluck", "mallet", "bell", "epiano", "ep_bell", "piano"):
        return _mallet_keys(model, f, pitch, dur_sec, vel, sr, rng)

    # Waveform synthesis with optional filter envelope
    rel = float(note.get("release", 0.35))
    gate = max(0.02, dur_sec)
    n_tot = int((gate + rel) * sr) + 64
    t = np.arange(n_tot) / sr
    wn = 2.0 * np.pi * f * t

    if model in ("bass_synth", "synth_saw", "synth_square", "synth_chiff"):
        c1 = note.get("detune_cents", 8 if model != "synth_square" else 6)
        osc = 0.55 * _saw(f * t * (2 ** (c1 / 1200))) + 0.45 * _saw(f * t)
        if model == "synth_square":
            width = 0.5 + 0.15 * np.sin(2 * np.pi * 4.8 * t)
            osc = 0.5 * _pulse(f * t, 0.5) + 0.5 * _pulse(f * t, width)
        elif model == "synth_chiff":
            osc = _pulse(f * t, 0.25) + rng.normal(0, 0.5, n_tot) * np.exp(-t / 0.06)
        cutoff = np.full(n_tot, 2400.0) if model.startswith("synth") else np.full(n_tot, 1600.0)
        base_c = 260.0 if model == "bass_synth" else 420.0
        sweep = (3800.0 + 2400.0 * v) if model.startswith("synth") else 1500.0
        cutoff = base_c + sweep * (0.35 + 0.65 * v) * np.exp(-t / (0.28 if model.startswith("synth") else 0.12))
        osc = _svf_sr(osc, cutoff, 1.4 if model == "synth_square" else 1.2, 0, float(sr))
        env = _soft_gate(t, gate, 0.008, rel)
        y = np.tanh(osc * 2.2) * env * (0.35 + 0.5 * v)
        if model == "bass_synth":
            y += 0.32 * np.sin(wn) * env * v
        return y

    if model == "bass_reese":
        osc = sum(_saw(f * t * (2 ** (c / 1200.0)) + rng.random()) for c in (-19, -7, 7, 19))
        cutoff = 360.0 + 1100.0 * v * np.exp(-t / 0.35) + 80.0 * np.sin(2 * np.pi * 0.8 * t)
        osc = _svf_sr(osc, cutoff, 1.3, 0, float(sr))
        env = _soft_gate(t, gate, 0.015, rel)
        y = np.tanh(osc * 2.8) * 0.45 + 0.45 * np.sin(wn)
        return y * env * (0.4 + 0.5 * v)

    if model == "bass_808":
        glide_hz = 0.0
        if "slide_to" in note:
            from .theory import note_to_midi
            f_end = midi_to_freq(note_to_midi(note["slide_to"]))
        else:
            f_end = f
        f_sweep = f * 1.7 * np.exp(-t / 0.028) + f_end * (1 - np.exp(-t / 0.028))
        phase = np.cumsum(f_sweep) / sr
        env = _soft_gate(t, gate, 0.003, max(0.35, rel))
        env *= (0.55 + 0.45 * np.exp(-t / 1.4))
        return np.tanh(1.6 * np.sin(2 * np.pi * phase)) * env * (0.5 + 0.45 * v)

    if model in ("bass_finger", "bass_pick", "bass_slap"):
        cfg = {
            "bass_finger": (0.4, 0.995, 0.26, 3.0),
            "bass_pick": (0.6, 0.995, 0.2, 1.5),
            "bass_slap": (0.8, 0.992, 0.14, 0.8),
        }[model]
        gate_k = gate if not palm else min(gate, 0.09)
        t60_bass = 4.0 * (0.7 + 0.4 * vel)
        out = _ks_render(float(sr), float(f), int((gate_k + 0.35) * sr), int(gate_k * sr),
                         cfg[0], t60_bass, cfg[2], cfg[3] / 1000.0, 0.0, 0.3, 0.0, 5.0, bool(palm),
                         int(rng.integers(1, 999999)))
        # Lowpass warmth + finger pop
        cutoff = np.full(len(out), 1800 if model != "bass_slap" else 4200.0)
        out = _svf_sr(out, cutoff, 0.9, 0, float(sr))
        pop = rng.normal(0, 1, len(out)) * np.exp(-np.arange(len(out)) / (sr * 0.008))
        pop = _svf_sr(pop, np.full(len(out), 900.0), 2.0, 1, float(sr))
        pop_gain = 0.7 if model == "bass_slap" else 0.15
        return (out + pop * pop_gain) * (0.5 + 0.5 * v)

    if model == "supersaw" or model == "supersaw_soft":
        dets = [-22, -12, -5, 0, 5, 12, 22] if model == "supersaw" else [-14, -7, 0, 7, 14]
        n_v = len(dets)
        left = np.zeros(n_tot)
        right = np.zeros(n_tot)
        base_phase = rng.random(n_v)
        for i, d in enumerate(dets):
            ff = f * (2 ** (d / 1200.0))
            ph = ff * t + base_phase[i]
            s = _saw(ph)
            if i % 2 == 0:
                left += s * 0.6
                right += s * 0.2
            else:
                left += s * 0.2
                right += s * 0.6
        left /= math.sqrt(n_v)
        right /= math.sqrt(n_v)
        fc_l = 900.0 + 4500.0 * v * (1 - np.exp(-t / 0.04)) if model == "supersaw" else np.full(n_tot, 1800.0)
        cutoff_l = np.broadcast_to(fc_l, (n_tot,)).copy()
        left = _svf_sr(left, cutoff_l, 0.85, 0, float(sr))
        right = _svf_sr(right, cutoff_l * 1.04, 0.85, 0, float(sr))
        env = _soft_gate(t, gate, 0.012 if model == "supersaw" else 0.12, rel)
        return np.column_stack([left, right]) * env[:, None] * (0.4 + 0.45 * v)

    if model in ("synth_pluck",):
        osc = 0.6 * _saw(f * t) + 0.4 * _pulse(f * t * 2.0, 0.25)
        cutoff = 520.0 + (4800.0 * v + 1000.0) * np.exp(-t / 0.09)
        y = _svf_sr(osc, cutoff, 1.5, 0, float(sr))
        env = _soft_gate(t, gate, 0.004, max(0.16, rel))
        return np.tanh(y * 1.8) * env * (0.4 + 0.5 * v)

    if model == "chiptune_pulse":
        duty = float(note.get("duty", 0.125))
        y = _pulse(f * t, duty)
        if dur_sec > 0.6 and note.get("vibrato", True) is not False:
            t_vib = np.maximum(0, t - 0.2)
            y = _pulse(np.cumsum(f * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t_vib))) / sr, duty)
        env = _soft_gate(t, gate, 0.003, 0.06)
        # Slight stepped decay like NES volume envelope
        env *= np.where(t < gate, np.clip(1.0 - t / max(0.2, gate) * 0.25, 0.65, 1.0), 1.0)
        return y * env * (0.25 + 0.35 * v)

    if model == "chiptune_tri":
        tri = 2.0 * np.abs(2.0 * ((f * t + 0.25) % 1.0) - 1.0) - 1.0
        y = np.round(tri * 15.0) / 15.0
        env = _soft_gate(t, gate, 0.004, 0.05)
        return y * env * (0.5 + 0.4 * v)

    if model in ("pad_warm", "pad_dark", "pad_sweep"):
        osc = np.zeros(n_tot)
        for d in (-11, -4, 0, 5, 12):
            osc += _saw(f * t * (2 ** (d / 1200.0)) + rng.random()) * 0.25
        if model == "pad_dark":
            fc = np.full(n_tot, 620.0) + 180.0 * np.sin(2 * np.pi * 0.22 * t)
        elif model == "pad_sweep":
            fc = 450.0 + 2400.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.18 * t))
        else:
            fc = 1100.0 + 350.0 * np.sin(2 * np.pi * 0.14 * t)
        y = _svf_sr(osc, fc, 0.8, 0, float(sr))
        env = _soft_gate(t, gate, min(0.85, max(0.06, dur_sec * 0.3)), 1.2)
        return y * env * (0.45 + 0.35 * v)

    if model in ("choir_pad",):
        osc = np.zeros(n_tot)
        for d in (-9, -3, 0, 4, 10):
            vib = 1.0 + 0.004 * np.sin(2 * np.pi * (4.8 + d * 0.07) * t + d)
            osc += _saw(np.cumsum(f * (2 ** (d / 1200.0)) * vib) / sr + rng.random()) * 0.22
        # Vowel 'ah' formants via parallel bandpasses
        bp1 = _svf_sr(osc, np.full(n_tot, 800.0), 5.5, 1, float(sr))
        bp2 = _svf_sr(osc, np.full(n_tot, 1180.0), 6.5, 1, float(sr))
        bp3 = _svf_sr(osc, np.full(n_tot, 2800.0), 7.0, 1, float(sr))
        y = bp1 * 1.4 + bp2 * 0.9 + bp3 * 0.35
        env = _soft_gate(t, gate, min(0.6, max(0.05, dur_sec * 0.25)), 1.0)
        return y * env * (0.9 + 0.6 * v)

    if model in ("bell_pad", "glass_pad", "pad_sweep_bell"):
        ratios = [1.0, 2.0, 2.756, 5.404] if model == "glass_pad" else [1.0, 1.498, 2.0, 3.01]
        decays = [2.8, 1.9, 1.2, 0.6]
        y = np.zeros(n_tot)
        for r, dc in zip(ratios, decays):
            if f * r < 16000:
                y += np.sin(2 * np.pi * f * r * t + rng.random() * 0.2) * np.exp(-t / dc) / (r ** 0.7)
        env = _soft_gate(t, gate, min(0.4, max(0.02, dur_sec * 0.15)), 1.5)
        return y * env * (0.3 + 0.35 * v)

    if model in ("strings", "strings_slow", "strings_solo", "brass", "brass_solo", "reed", "flute", "organ"):
        return _acoustic_fallback(model, f, gate, vel, sr, t, env_fn=_soft_gate, rng=rng, note=note)

    if model in ("drum_timpani", "drum_taiko"):
        return synth_drum("drum_timpani" if model == "drum_timpani" else "drum_taiko", "cinematic", vel, sr, pitch=pitch, dur_sec=gate)

    # Default saw lead
    osc = 0.5 * _saw(f * t) + 0.5 * _saw(f * t * 1.006)
    cutoff = 600.0 + 3600.0 * np.exp(-t / 0.35)
    y = _svf_sr(osc, cutoff, 1.3, 0, float(sr))
    return y * _soft_gate(t, gate, 0.01, rel) * (0.4 + 0.5 * v)


def _mallet_keys(model: str, f: float, pitch: int, dur_sec: float, vel: float, sr: int, rng) -> np.ndarray:
    rel = 0.3 if model != "piano" else 0.32
    gate = max(0.04, dur_sec)
    # Let acoustic piano ring naturally up to ~6s unless gated shorter
    tail = 1.6 if model in ("bell",) else (0.9 if model in ("mallet",) else (3.2 if model == "piano" else 1.4))
    n_tot = int((gate + max(rel, tail * 0.35)) * sr) + 32
    t = np.arange(n_tot) / sr
    v = _vel_curve(vel)
    y = np.zeros(n_tot)

    if model == "piano":
        bright = 0.75 + 0.7 * v
        B = 0.00014 + 0.00055 * math.exp(-f / 380.0)
        max_p = min(32, int(15000.0 / max(30.0, f)))
        tau_base = min(5.5, max(0.7, 2.4 * (261.63 / f) ** 0.62))
        for n in range(1, max_p + 1):
            fn = n * f * math.sqrt(1.0 + B * n * n)
            if fn > sr * 0.45:
                break
            amp = (1.0 / (n ** (1.05 - 0.18 * min(1.5, bright)))) * math.exp(-n / (2.6 + 4.2 * v * bright))
            # Soundboard formants around 250Hz and 2.4kHz
            formant = 1.0 + 0.35 * math.exp(-((fn - 250) / 120) ** 2) + 0.22 * math.exp(-((fn - 2400) / 700) ** 2)
            amp *= formant
            tau1 = tau_base / (1.0 + 0.22 * n)
            tau2 = tau1 * 2.8
            # Two slightly detuned unison strings -> natural piano beating
            det = 1.0 + (0.0005 + 0.0005 * math.sin(n * 2.3)) * (0.6 + 0.5 * v)
            s1 = np.sin(2 * np.pi * fn * t) * (0.62 * np.exp(-t / tau1) + 0.38 * np.exp(-t / tau2))
            s2 = np.sin(2 * np.pi * fn * det * t + 0.4) * 0.5 * np.exp(-t / (tau2 * 1.1))
            y += amp * (s1 + s2)
        # Hammer felt strike noise
        nh = min(n_tot, int(sr * 0.012))
        hammer = rng.normal(0, 1, nh)
        hammer = np.convolve(hammer, np.ones(3) / 3, mode="same")
        y[:nh] += hammer * 0.08 * v * np.exp(-np.arange(nh) / (sr * 0.0028))
        # Damper release after gate
        env = np.ones(n_tot)
        rel_mask = t > gate
        env[rel_mask] = np.exp(-(t[rel_mask] - gate) / 0.085)
        atk_mask = t < 0.0025
        env[atk_mask] = t[atk_mask] / 0.0025
        y *= env
        peak = np.max(np.abs(y)) + 1e-12
        return y / peak * (0.08 + 0.72 * v)

    if model in ("epiano", "ep_bell"):
        ratio_bell = 14.0 if model == "ep_bell" else 10.0
        mod_index = (0.7 + 2.4 * v) * np.exp(-t / (0.55 if model == "epiano" else 0.35)) + 0.25
        carr = np.sin(2 * np.pi * f * t + mod_index * np.sin(2 * np.pi * f * t))
        bell_mod = (0.28 * v * math.exp(-0) * np.exp(-t / 0.16)) * np.sin(2 * np.pi * min(f * ratio_bell, sr * 0.4) * t)
        trem = 1.0 - 0.18 * (0.5 + 0.5 * np.sin(2 * np.pi * 4.6 * t))
        env = _soft_gate(t, gate, 0.004, 0.28)
        y = (carr * 0.85 + bell_mod + 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t / 0.9)) * env * trem
        peak = np.max(np.abs(y)) + 1e-12
        return y / peak * (0.12 + 0.78 * v)

    if model == "bell":
        partials = [(1.0, 1.0, 2.8), (2.0, 0.45, 1.9), (2.756, 0.35, 1.3), (4.07, 0.2, 0.8), (5.404, 0.12, 0.45)]
    elif model == "mallet":
        partials = [(1.0, 1.0, 0.55), (3.98, 0.28, 0.18), (9.2, 0.09, 0.06), (2.0, 0.08, 0.4)]
    else:  # pluck (harpsichord, clavinet)
        partials = [(n, (1.0 if n % 2 else 0.6) / n, 0.9 / (n ** 0.4)) for n in range(1, min(16, int(12000 / f)) + 1)]
    for r, a, dc in partials:
        if f * r < sr * 0.45:
            y += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dc)
    env = _soft_gate(t, gate, 0.003 if model != "pluck" else 0.0015, 0.12 if model != "pluck" else 0.08)
    y *= env
    n_atk = min(n_tot, int(sr * 0.005))
    y[:n_atk] += rng.normal(0, 0.12, n_atk) * np.exp(-np.arange(n_atk) / (sr * 0.0012))
    peak = np.max(np.abs(y)) + 1e-12
    return y / peak * (0.35 + 0.45 * v)


def _acoustic_fallback(model, f, gate, vel, sr, t, env_fn, rng, note):
    v = _vel_curve(vel)
    n_tot = len(t)
    # A slight pitch settling at onset, delayed vibrato and a moving breath/bow envelope.
    rate = rng.uniform(4.85, 5.45)
    depth = float(note.get('vibrato', 0.22 if model == 'flute' else 0.32))
    vibrato = np.sin(2*np.pi*rate*t + rng.uniform(0, 2*np.pi)) * np.clip((t-0.16)/0.32, 0, 1)
    phase = np.cumsum(f * (1 + 0.009*depth*vibrato - 0.003*np.exp(-t/0.035))) / sr
    det_list = [-6, -2, 2, 6] if model in ('strings', 'strings_slow') else [-2, 0, 2]
    osc = np.zeros(n_tot)
    if model not in ('flute', 'organ', 'reed'):
        for d in det_list:
            osc += _saw(phase * (2 ** (d / 1200.0)) + rng.random()) / len(det_list)
    if model in ("brass", "brass_solo"):
        fc = 500.0 + 2600.0 * v * np.minimum(1.0, t / 0.07) * np.exp(-np.maximum(0, t - 0.06) / 0.5)
        osc = _svf_sr(osc, fc, 1.2, 0, float(sr))
        atk = 0.045
    elif model in ("strings", "strings_slow", "strings_solo"):
        fc = np.full(n_tot, 1250.0 + 1450 * v)
        osc = _svf_sr(osc, fc, 0.7, 0, float(sr))
        atk = min(0.5, max(0.04, gate * 0.2)) if model == "strings_slow" else 0.12
    elif model == "organ":
        draw = [(0.5, 0.6), (1.5, 0.5), (1.0, 1.0), (2.0, 0.8), (3.0, 0.5), (4.0, 0.7), (6.0, 0.3), (8.0, 0.35)]
        osc = sum(w * np.sin(2 * np.pi * f * r * t) for r, w in draw)
        osc *= 1.0 - 0.15 * np.sin(2 * np.pi * 6.2 * t)
        atk = 0.008
    elif model == "flute":
        breath = _lp(rng.normal(0, 1, n_tot), 4800, sr)
        osc = (0.84 * np.sin(2*np.pi*phase) + (0.05+0.16*v)*np.sin(4*np.pi*phase)
               + 0.055*v*np.sin(6*np.pi*phase) + breath*(0.013 + 0.07*np.exp(-t/0.065)))
        atk = 0.06
    else:  # reed
        osc = _pulse(phase, 0.42)
        osc = _svf_sr(osc, np.full(n_tot, 1800.0), 1.5, 0, float(sr))
        atk = 0.04
    env = env_fn(t, gate, min(atk, gate*0.48), min(0.35, 0.12 + gate*0.28))
    if model != 'organ':
        progress = np.minimum(1, t/gate)
        env *= 0.91 + 0.13*np.sin(np.pi*progress) - 0.055*progress
    return osc * env * (0.13 + 0.67 * v)


# ---------------- Synthesized drum voices ----------------

def _metal_bank(sr, dur, ratios=(205.3, 304.4, 369.6, 522.7, 540.0, 800.0), base=1.0):
    t = np.arange(int(dur * sr)) / sr
    y = np.zeros_like(t)
    for r in ratios:
        y += np.sign(np.sin(2 * np.pi * r * base * t))
    return y / len(ratios)


@njit(cache=True)
def _hp_fast(x, alpha):
    n = len(x)
    out = np.empty(n)
    prev_x = x[0]
    prev_y = 0.0
    for i in range(n):
        prev_y = alpha * (prev_y + x[i] - prev_x)
        prev_x = x[i]
        out[i] = prev_y
    return out


@njit(cache=True)
def _lp_fast(x, alpha):
    n = len(x)
    out = np.empty(n)
    prev_y = 0.0
    for i in range(n):
        prev_y = prev_y + alpha * (x[i] - prev_y)
        out[i] = prev_y
    return out


def _hp(x, cutoff, sr):
    alpha = math.exp(-2.0 * math.pi * cutoff / sr)
    return _hp_fast(np.ascontiguousarray(x, dtype=np.float64), float(alpha))


def _lp(x, cutoff, sr):
    alpha = 1.0 - math.exp(-2.0 * math.pi * cutoff / sr)
    return _lp_fast(np.ascontiguousarray(x, dtype=np.float64), float(alpha))


def synth_drum(voice: str, kit: str, vel: float, sr: int = 44100, pitch: int = 36, dur_sec: float | None = None) -> np.ndarray:
    """Synthesize one drum hit (mono or stereo float64)."""
    v = _vel_curve(vel)
    rng = np.random.default_rng(int(pitch) * 131 + int(vel * 100) + len(voice) * 7)
    sr_f = float(sr)

    def finish(y, peak=0.85):
        y = np.asarray(y, dtype=np.float64)
        m = np.max(np.abs(y)) + 1e-12
        return y / m * peak * (0.3 + 0.7 * v)

    if voice in ("kick", "kick_808", "kick_909"):
        if voice == "kick_808":
            dur = dur_sec if dur_sec and dur_sec > 0.05 else 0.62
            dur = min(2.0, max(0.18, dur))
            t = np.arange(int(dur * sr)) / sr
            f = 42.0 + 125.0 * np.exp(-t / 0.03)
            ph = np.cumsum(f) / sr
            env = np.exp(-t / (dur * 0.38))
            y = np.sin(2 * np.pi * ph) * env
            y += 0.12 * np.exp(-t / 0.004) * rng.normal(0, 1, len(t))
            y = np.tanh(y * 2.4)
            return finish(y, 0.95)
        if voice == "kick_909":
            dur = 0.34
            t = np.arange(int(dur * sr)) / sr
            f = 50.0 + 220.0 * np.exp(-t / 0.016) + 60.0 * np.exp(-t / 0.08)
            ph = np.cumsum(f) / sr
            y = np.sin(2 * np.pi * ph) * np.exp(-t / 0.11)
            click = _hp(rng.normal(0, 1, len(t)), 1800, sr) * np.exp(-t / 0.0025) * 0.7
            return finish(np.tanh((y + click) * 2.6), 0.95)
        dur = 0.32
        t = np.arange(int(dur * sr)) / sr
        f0 = 52.0 if kit in ("jazz", "brush") else (62.0 if kit in ("power", "rock") else 56.0)
        f = f0 + 165.0 * np.exp(-t / 0.024) + 55.0 * np.exp(-t / 0.09)
        ph = np.cumsum(f) / sr
        body = np.sin(2 * np.pi * ph) * np.exp(-t / (0.13 if kit == "lofi" else 0.17))
        click = _hp(rng.normal(0, 1, len(t)), 2200, sr) * np.exp(-t / 0.0018) * (0.4 if kit in ("jazz", "brush") else 0.65)
        y = np.tanh((body + click) * 1.9)
        return finish(y, 0.9)

    if voice in ("snare", "snare_808", "snare_909"):
        dur = 0.28 if voice != "snare_909" else 0.34
        t = np.arange(int(dur * sr)) / sr
        body_f = 168.0 if voice == "snare_808" else (192.0 if kit in ("jazz", "brush") else 182.0)
        body = (np.sin(2 * np.pi * body_f * t) * 0.6 + np.sin(2 * np.pi * body_f * 1.83 * t) * 0.35) * np.exp(-t / 0.055)
        noise = rng.normal(0, 1, len(t))
        # Bandpass-like snare wires via LP then HP
        bp = _hp(_lp(noise, 8200, sr), 900 if voice != "snare_808" else 1400, sr)
        wires = bp * np.exp(-t / (0.13 if voice != "snare_808" else 0.09)) * (0.6 if kit in ("jazz", "brush") else 1.0)
        y = body * 0.8 + wires * 0.9
        return finish(np.tanh(y * 1.5), 0.8)

    if voice in ("clap", "clap_808"):
        dur = 0.28
        t = np.arange(int(dur * sr)) / sr
        noise = _lp(_hp(rng.normal(0, 1, len(t)), 650, sr), 4200, sr)
        env = np.zeros_like(t)
        for off_ms, amp in [(0, 0.85), (9, 0.8), (19, 0.75), (30, 1.0)]:
            off = int(off_ms * sr / 1000)
            seg = np.exp(-np.arange(len(t) - off) / (sr * (0.0035 if off_ms < 30 else 0.055)))
            env[off:] += amp * seg
        return finish(noise * env, 0.7)

    if voice in ("closed_hat", "hat_808", "hat_909", "pedal_hat"):
        dur = 0.11 if voice == "pedal_hat" else (0.075 if voice in ("closed_hat", "hat_808") else 0.11)
        t = np.arange(int(dur * sr)) / sr
        if voice == "hat_808":
            raw = _metal_bank(sr, dur, base=1.6)
        else:
            raw = 0.5 * _metal_bank(sr, dur) + 0.5 * rng.normal(0, 1, len(t))
        hp_cut = 8200 if voice in ("closed_hat", "pedal_hat") else 7200
        y = _hp(raw, hp_cut, sr)
        decay = 0.028 if voice == "hat_808" else (0.04 if voice == "hat_909" else (0.024 if voice != "pedal_hat" else 0.032))
        env = np.exp(-t / decay) + 0.08 * np.exp(-t / 0.004)
        return finish(y * env, 0.55)

    if voice in ("open_hat", "ohat_808", "ohat_909"):
        dur = 0.55 if voice == "ohat_808" else 0.45
        t = np.arange(int(dur * sr)) / sr
        raw = 0.65 * _metal_bank(sr, dur) + 0.35 * rng.normal(0, 1, len(t))
        y = _hp(raw, 6800, sr)
        env = np.exp(-t / (0.18 if voice == "ohat_808" else 0.14))
        return finish(y * env, 0.6)

    if voice in ("crash", "ride", "ride_bell", "china", "splash"):
        dur = {"crash": 2.6, "ride": 1.6, "ride_bell": 1.1, "china": 1.25, "splash": 0.55}[voice]
        n = int(dur * sr)
        t = np.arange(n) / sr
        # Metallic modal cluster + broadband sizzle (stereo decorrelated)
        l = np.zeros(n)
        r = np.zeros(n)
        modes = [412, 587, 833, 1193, 1617, 2309, 3167, 4283, 5717, 7129] if voice != "china" else [377, 619, 941, 1381, 1921, 2777, 3943]
        scale_m = {"ride": 1.32, "ride_bell": 1.85, "china": 0.72, "splash": 1.45, "crash": 1.0}[voice]
        for m_idx, fm in enumerate(modes):
            fm *= scale_m * (0.97 + 0.06 * rng.random())
            amp = (1.0 / (m_idx + 1.5)) * (0.5 if m_idx < 3 and voice == "ride" else 1.0)
            tau = (0.6 if voice in ("ride", "ride_bell") and m_idx < 4 else 0.3) + 1.4 * math.exp(-m_idx * 0.35)
            l += amp * np.sin(2 * np.pi * fm * t + rng.random() * 6) * np.exp(-t / tau)
            r += amp * np.sin(2 * np.pi * (fm * 1.003) * t + rng.random() * 6) * np.exp(-t / tau)
        nl = _hp(rng.normal(0, 1, n), 3200 if voice not in ("crash", "china") else 2400, sr)
        nr = _hp(rng.normal(0, 1, n), 3200 if voice not in ("crash", "china") else 2400, sr)
        wash_tau = 0.85 if voice == "crash" else (0.55 if voice == "ride" else (0.32 if voice == "china" else 0.18))
        if voice == "ride_bell":
            wash_tau = 0.14
            l *= 0.7
            r *= 0.7
            nl *= 0.35
            nr *= 0.35
        env = np.exp(-t / wash_tau) * (1.0 - np.exp(-t / 0.0015))
        out_l = l * 0.6 * env + nl * 0.45 * env
        out_r = r * 0.6 * env + nr * 0.45 * env
        out = np.column_stack([out_l, out_r])
        return finish(out, 0.58 if voice == "crash" else 0.5)

    if voice in ("tom_low", "tom_mid", "tom_high", "conga_high", "conga_low", "bongo_high", "bongo_low"):
        base_f = {"tom_low": 82, "tom_mid": 112, "tom_high": 155, "conga_high": 205, "conga_low": 145, "bongo_high": 290, "bongo_low": 230}[voice]
        decay = 0.26 if voice.startswith("tom") else 0.11
        dur = decay * 2.4
        t = np.arange(int(dur * sr)) / sr
        f = base_f * (1.0 + 0.32 * np.exp(-t / 0.022))
        ph = np.cumsum(f) / sr
        body = np.sin(2 * np.pi * ph) * np.exp(-t / decay) + 0.25 * np.sin(4 * np.pi * ph) * np.exp(-t / (decay * 0.4))
        skin = rng.normal(0, 1, len(t)) * np.exp(-t / 0.0025) * 0.5
        return finish(np.tanh((body + skin) * 1.8), 0.78)

    if voice == "rim":
        dur = 0.06
        t = np.arange(int(dur * sr)) / sr
        y = (np.sin(2 * np.pi * 510 * t) + 0.6 * np.sin(2 * np.pi * 890 * t)) * np.exp(-t / 0.012)
        return finish(y, 0.7)

    if voice == "cowbell":
        dur = 0.26
        t = np.arange(int(dur * sr)) / sr
        y = np.sign(np.sin(2 * np.pi * 540 * t)) + np.sign(np.sin(2 * np.pi * 845 * t))
        y = _hp(_lp(y, 3800, sr), 380, sr) * np.exp(-t / 0.075)
        return finish(y, 0.65)

    if voice == "tambourine":
        dur = 0.22
        t = np.arange(int(dur * sr)) / sr
        n = rng.normal(0, 1, len(t))
        met = _hp(_lp(n, 9500, sr), 4200, sr)
        env = np.exp(-t / 0.065) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 55 * t)))
        return finish(met * env, 0.55)

    if voice == "shaker":
        dur = 0.11 if dur_sec is None else min(0.2, max(0.05, dur_sec))
        t = np.arange(int(dur * sr)) / sr
        n = _hp(_lp(rng.normal(0, 1, len(t)), 11000, sr), 3800, sr)
        env = np.exp(-((t - 0.018) / 0.012) ** 2) + 0.5 * np.exp(-((t - 0.055) / 0.018) ** 2)
        return finish(n * env, 0.45)

    if voice in ("claves", "woodblock"):
        f0 = 2450.0 if voice == "claves" else 920.0
        dur = 0.05
        t = np.arange(int(dur * sr)) / sr
        y = (np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 1.42 * t)) * np.exp(-t / (0.009 if voice == "claves" else 0.016))
        return finish(y, 0.65)

    if voice == "drum_taiko":
        dur = min(3.0, max(0.6, dur_sec or 1.2))
        t = np.arange(int(dur * sr)) / sr
        f0 = max(38.0, 440.0 * 2 ** ((pitch - 69) / 12.0)) if pitch else 62.0
        f0 = min(180.0, f0)
        f = f0 * (1 + 0.45 * np.exp(-t / 0.035))
        ph = np.cumsum(f) / sr
        body = np.sin(2 * np.pi * ph) * np.exp(-t / 0.45) + 0.3 * np.sin(4 * np.pi * ph) * np.exp(-t / 0.16)
        thump = _lp(rng.normal(0, 1, len(t)), 600, sr) * np.exp(-t / 0.025)
        return finish(np.tanh((body + thump * 0.8) * 2.0), 0.92)

    if voice == "drum_timpani":
        f0 = 440.0 * 2 ** ((pitch - 69) / 12.0)
        dur = min(4.0, max(0.8, dur_sec or 1.6))
        t = np.arange(int(dur * sr)) / sr
        ratios = [1.0, 1.498, 1.99, 2.42, 2.91]
        y = sum((np.sin(2 * np.pi * f0 * r * t) * (1.0 / (i + 1))) * np.exp(-t / (0.9 / (i + 1))) for i, r in enumerate(ratios))
        y += _lp(rng.normal(0, 1, len(t)), 800, sr) * np.exp(-t / 0.008) * 0.3
        return finish(y, 0.8)

    if voice == "bell":
        dur = 0.6
        t = np.arange(int(dur * sr)) / sr
        return finish(np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.15), 0.4)

    # Fallback generic percussion tick
    t = np.arange(int(0.1 * sr)) / sr
    return finish(np.sin(2 * np.pi * 400 * t) * np.exp(-t / 0.02), 0.5)

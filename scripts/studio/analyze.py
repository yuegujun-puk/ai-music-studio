"""Audio and musical score diagnostics for self-checking AI compositions."""
from __future__ import annotations

import math

import numpy as np
from scipy import signal

from . import fx
from .arrangement import arrangement_issues
from .presets import resolve_instrument
from .theory import parse_key


def _windowed_rms_db(x_mono: np.ndarray, sr: int, win_sec: float = 1.0, hop_sec: float = 0.5) -> np.ndarray:
    win = int(win_sec * sr)
    hop = int(hop_sec * sr)
    if len(x_mono) < win:
        r = math.sqrt(float(np.mean(x_mono ** 2)) + 1e-12)
        return np.array([20 * np.log10(max(r, 1e-12))])
    starts = np.arange(0, len(x_mono) - win + 1, hop)
    vals = []
    for s in starts:
        seg = x_mono[s:s + win]
        r = math.sqrt(float(np.mean(seg ** 2)) + 1e-12)
        vals.append(20 * np.log10(max(r, 1e-12)))
    return np.asarray(vals)


def analyze_audio(x: np.ndarray, sr: int, target_lufs: float | None = None) -> dict:
    y = fx.to_stereo(np.asarray(x, dtype=np.float64))
    mono = (y[:, 0] + y[:, 1]) * 0.5
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    peak_db = fx.lin_to_db(peak)
    tp_db = fx.true_peak_db(y, sr)
    lufs = fx.lufs_integrated(y, sr)
    clip_count = int(np.sum(np.abs(y) >= 0.999))

    l, r = y[:, 0], y[:, 1]
    denom = float(np.sqrt(np.sum(l ** 2) * np.sum(r ** 2)) + 1e-12)
    corr = float(np.sum(l * r) / denom)
    mid = (l + r) * 0.5
    side = (l - r) * 0.5
    side_ratio = math.sqrt(float(np.mean(side ** 2)) / (float(np.mean(mid ** 2)) + 1e-12))

    # Spectral balance via Welch PSD
    f, pxx = signal.welch(mono, fs=sr, nperseg=min(8192, max(256, len(mono))))
    df = f[1] - f[0] if len(f) > 1 else 1.0
    total_p = float(np.sum(pxx) * df) + 1e-20
    bands_def = {
        "sub_20_60Hz": (20, 60), "bass_60_250Hz": (60, 250), "lowmid_250_500Hz": (250, 500),
        "mid_500_2kHz": (500, 2000), "presence_2_6kHz": (2000, 6000), "air_6_16kHz": (6000, 16000),
    }
    bands_pct = {}
    for name, (lo, hi) in bands_def.items():
        mask = (f >= lo) & (f < hi)
        bands_pct[name] = round(100.0 * float(np.sum(pxx[mask]) * df) / total_p, 2)

    # Dynamics & silence
    rms_db = _windowed_rms_db(mono, sr, win_sec=1.0, hop_sec=0.5)
    p95 = float(np.percentile(rms_db, 95))
    p10 = float(np.percentile(rms_db, 10))
    dyn_range = max(0.0, p95 - p10)
    frame_len = int(0.05 * sr)
    n_frames = max(1, len(mono) // frame_len)
    frame_rms = [math.sqrt(float(np.mean(mono[i * frame_len:(i + 1) * frame_len] ** 2))) for i in range(n_frames)]
    silence_ratio = sum(1 for r in frame_rms if r < fx.db_to_lin(-50)) / float(len(frame_rms))
    dc_offset = float(np.mean(y, axis=0).max())

    issues = []
    if clip_count > 0:
        issues.append({"severity": "error", "message": f"检测到 {clip_count} 个采样点接近/达到满幅削波（>=0.999）。"})
    if tp_db > -0.1:
        issues.append({"severity": "warn", "message": f"真峰值 {tp_db:.2f} dBTP 偏高，有损编码（MP3）后可能产生削波；建议母带 Ceiling 设为 -1.0 dB。"})
    if target_lufs is not None and abs(lufs - target_lufs) > 1.2:
        issues.append({"severity": "info", "message": f"实测响度 {lufs:.1f} LUFS 与目标 {target_lufs:.1f} LUFS 偏差较大。"})
    if corr < 0.05:
        issues.append({"severity": "warn", "message": f"左右声道相关系数仅 {corr:.2f}，可能存在反相（单声道播放会变薄）。建议降低过宽的 chorus/stereo_width。"})
    if side_ratio > 1.4:
        issues.append({"severity": "warn", "message": f"侧声道能量占比过高（Side/Mid = {side_ratio:.2f}），低频或主体声像不稳。建议对贝斯/底鼓保持居中。"})
    if bands_pct["lowmid_250_500Hz"] > 42:
        issues.append({"severity": "info", "message": f"250-500Hz 低中频能量占比 {bands_pct['lowmid_250_500Hz']}% 偏高，混音可能偏闷/糊。可对铺底 Pad/吉他做 300Hz 衰减或低切。"})
    if bands_pct["bass_60_250Hz"] + bands_pct["sub_20_60Hz"] < 8:
        issues.append({"severity": "info", "message": "低频（20-250Hz）能量占比低于 8%，整体可能偏薄。检查是否有底鼓/贝斯或贝斯轨音量是否过低。"})
    if abs(dc_offset) > 0.002:
        issues.append({"severity": "warn", "message": f"检测到直流偏移 DC offset={dc_offset:.4f}，建议开启 20-30Hz 低切。"})
    if dyn_range < 3.0 and len(mono) / sr > 20:
        issues.append({"severity": "info", "message": f"动态范围约 {dyn_range:.1f} dB，整体很平。如果是非电子氛围风格，可尝试拉大段落对比、减少压缩。"})
    if silence_ratio > 0.4:
        issues.append({"severity": "info", "message": f"超过 40% 的时间接近静音，检查是否有乐谱时间单位填错（例如把秒当成拍）或音符过稀疏。"})
    if not issues:
        issues.append({"severity": "ok", "message": "技术指标良好：无削波、响度适中、相位与频谱分布正常。"})

    return {
        "duration_sec": round(len(y) / sr, 3),
        "sample_rate": sr,
        "channels": 2,
        "integrated_lufs": round(lufs, 2),
        "sample_peak_dbfs": round(peak_db, 2),
        "true_peak_dbtp": round(tp_db, 2),
        "clipped_samples": clip_count,
        "dynamic_range_db": round(dyn_range, 2),
        "stereo_correlation": round(corr, 3),
        "side_to_mid_ratio": round(side_ratio, 3),
        "silence_ratio": round(silence_ratio, 3),
        "dc_offset": round(dc_offset, 5),
        "spectral_bands_pct": bands_pct,
        "diagnostics": issues,
    }


def analyze_stem_levels(stem_rms_lufs: dict[str, float]) -> list[dict]:
    """Given {track_name: integrated_lufs}, report balance warnings."""
    issues = []
    if len(stem_rms_lufs) < 2:
        return issues
    vals = list(stem_rms_lufs.items())
    loudest = max(vals, key=lambda x: x[1])
    median_l = float(np.median([v for _, v in vals]))
    for name, lufs in vals:
        if lufs - median_l > 10.0 and lufs > -35:
            issues.append({"severity": "info", "message": f"声部「{name}」比中位电平高 {lufs - median_l:.1f} LU，可能盖过其他乐器（其 LUFS={lufs:.1f}）。"})
    return issues


def validate_score(score_in: dict, compiled: dict | None = None) -> list[dict]:
    issues = []
    if compiled is None:
        from .compiler import compile_score
        compiled = compile_score(score_in)
    tracks = compiled['tracks']
    issues.extend(arrangement_issues(compiled))
    try:
        key_pc, _, scale = parse_key(score_in.get("key", "C major"))
        key_pcs = {(key_pc + i) % 12 for i in scale}
        has_key = True
    except Exception:
        has_key = False
        key_pcs = set()

    total_notes = 0
    out_of_key = 0
    for tr in tracks:
        notes = tr.get("notes") or tr.get("_compiled_notes") or []
        is_drum = tr.get("is_drum", tr.get("_is_drum", False))
        name = tr.get("name", "?")
        if not notes:
            issues.append({"severity": "warn", "message": f"轨道「{name}」没有任何音符。"})
            continue
        total_notes += len(notes)
        pitches = [int(n["midi"]) for n in notes if "midi" in n]
        if is_drum:
            continue
        inst_key = tr.get("instrument", "piano.grand")
        try:
            _, preset = resolve_instrument(inst_key)
            cat = preset.get("category", "")
        except Exception:
            cat = ""
        lo, hi = min(pitches), max(pitches)
        if cat == "piano" and (lo < 21 or hi > 108):
            issues.append({"severity": "warn", "message": f"轨道「{name}」钢琴音域 {lo}..{hi} 超出 88 键钢琴物理音域（21..108）。"})
        if cat == "guitar":
            if lo < 36:
                issues.append({"severity": "warn", "message": f"吉他轨「{name}」最低音 MIDI={lo} 低于标准吉他调弦最低音（Drop 调弦也极少低于 33-38），请确认是否想写给贝斯。"})
            # Polyphony check: count overlapping chord sizes (only for non-palm-mute groups)
            secs_sorted = sorted(n.get("sec", n["t"] * 60.0 / float(score_in.get("bpm", 120))) for n in notes)
            max_poly = 1
            lo_i = 0
            for hi_i, st in enumerate(secs_sorted):
                while secs_sorted[lo_i] < st - 0.09:
                    lo_i += 1
                max_poly = max(max_poly, hi_i - lo_i + 1)
            if max_poly > 6:
                issues.append({"severity": "warn", "message": f"吉他轨「{name}」同一时刻出现 {max_poly} 个音（吉他只有 6 根弦，>6 无法真人演奏）。建议拆轨或用 power 和弦。"})
        if cat == "bass":
            if hi > 76:
                issues.append({"severity": "info", "message": f"贝斯轨「{name}」最高音 MIDI={hi} 偏高（贝斯常规在 E1-G4 之间），确认是否音区意图。"})
        if has_key and pitches:
            out_of_key += sum(1 for p in pitches if p % 12 not in key_pcs)

    tonal_total = sum(len(tr.get("notes") or []) for tr in tracks if not tr.get("is_drum", False))
    if has_key and tonal_total > 40 and out_of_key / max(1, tonal_total) > 0.22:
        pct = round(100.0 * out_of_key / tonal_total, 1)
        issues.append({"severity": "info", "message": f"{pct}% 的旋律/和声音符不在设定调式 {score_in.get('key')} 内。若用了借用和弦/布鲁斯音阶属正常，否则检查调号或和弦拼写。"})
    bpm = float(score_in.get("bpm", 120))
    if bpm > 240 or bpm < 40:
        issues.append({"severity": "warn", "message": f"BPM={bpm} 极端（常规 40-240）。"})
    if not issues:
        issues.append({"severity": "ok", "message": f"乐谱结构检查通过（共 {total_notes} 个音符事件，调性音高与乐器音域合理）。"})
    return issues

"""Multi-track renderer: SoundFont (FluidSynth) + built-in DSP synth, FX buses, mastering and exports."""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from . import fx, synth
from .performance import lead_windows
from .analyze import analyze_audio, analyze_stem_levels, validate_score
from .compiler import compile_score, attach_tempo_map
from .midi_io import write_score_midi, read_midi
from .presets import resolve_amp, resolve_drum

COMMON_SF2_PATHS = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/soundfonts/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/default-GM.sf2",
    "/usr/share/soundfonts/default-GM.sf2",
    "/usr/share/soundfonts/fluid-soundfont.sf2",
    "/usr/share/soundfonts/GeneralUser_GS.sf2",
    "/usr/share/soundfonts/soundfont.sf2",
    "/usr/share/soundfonts/FluidR3_GS.sf2",
    "/opt/soundfonts/FluidR3_GM.sf2",
    str(Path.home() / ".cache/ai-music-studio/FluidR3_GM.sf2"),
    str(Path.home() / ".local/share/soundfonts/FluidR3_GM.sf2"),
]


def find_soundfont(explicit: str | None = None) -> str | None:
    candidates = []
    if explicit:
        candidates.append(explicit)
    if os.environ.get("MUSIC_STUDIO_SF2"):
        candidates.append(os.environ["MUSIC_STUDIO_SF2"])
    candidates.extend(COMMON_SF2_PATHS)
    # Glob any sf2 in common folders
    for folder in ("/usr/share/sounds/sf2", "/usr/share/soundfonts", str(Path.home() / ".cache/ai-music-studio")):
        if os.path.isdir(folder):
            candidates.extend(sorted(str(p) for p in Path(folder).glob("*.sf2")))
    for p in candidates:
        if p and os.path.isfile(p) and os.path.getsize(p) > 1_000_000:
            return os.path.abspath(p)
    return None


def environment_info(explicit_sf2: str | None = None) -> dict:
    fluidsynth_bin = shutil.which("fluidsynth")
    ffmpeg_bin = shutil.which("ffmpeg")
    sf2 = find_soundfont(explicit_sf2)
    try:
        import numba
        numba_ver = numba.__version__
    except ImportError:
        numba_ver = None
    return {
        "fluidsynth": fluidsynth_bin,
        "soundfont": sf2,
        "sf2_ready": bool(fluidsynth_bin and sf2),
        "ffmpeg": ffmpeg_bin,
        "numba": numba_ver,
        "cpu_count": os.cpu_count(),
    }


def _active_rms(x: np.ndarray, sr: int) -> float:
    mono = (x[:, 0] + x[:, 1]) * 0.5
    hop = int(sr * 0.05)
    if len(mono) < hop:
        return float(np.sqrt(np.mean(mono ** 2) + 1e-12))
    n_f = len(mono) // hop
    powers = np.array([float(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) for i in range(n_f)])
    if len(powers) == 0 or np.max(powers) < 1e-12:
        return 0.0
    active = powers[powers > np.max(powers) * 0.004]  # within ~24dB of peak frame
    return float(np.sqrt(np.mean(active)))


def _normalize_stem(x: np.ndarray, sr: int, target_rms: float = 0.13) -> tuple[np.ndarray | None, bool]:
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    if x.ndim == 1:
        x = np.column_stack([x, x])
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    if peak < 1e-4:
        return x, False
    rms = _active_rms(x, sr)
    if rms < 1e-6:
        return x, False
    scale = min(target_rms / rms, 0.92 / peak)
    return x * scale, True


def _fit_length(x: np.ndarray, n_samples: int) -> np.ndarray:
    if len(x) >= n_samples:
        return x[:n_samples]
    pad = np.zeros((n_samples - len(x), x.shape[1] if x.ndim > 1 else 1))
    return np.vstack([x, pad])


def _render_sf2_track(track: dict, score: dict, sf2_path: str, fluidsynth_bin: str, work_dir: Path, ch: int) -> np.ndarray:
    sr = int(score["sample_rate"])
    n_samples = int(round(score["duration_sec"] * sr))
    safe_id = re.sub(r"[^a-zA-Z0-9]+", "_", track["name"])[:30] or "track"
    mid_path = work_dir / f'sf2_{id(track)}_{safe_id}.mid'
    wav_path = mid_path.with_suffix('.wav')

    adapter_tr = {
        "name": track["name"],
        "program": track["program"],
        "bank": track["bank"],
        "gain_db": track["gain_db"],
        "pan": track["pan"],
        "reverb": 0.0,
        "_compiled_notes": track["notes"],
        "_is_drum": track["is_drum"],
        "_sustain_secs": track["sustain_secs"],
    }
    view = {
        "bpm": score["bpm"],
        "time_signature": score["time_signature"],
        "_total_beats_with_tail": score["_total_beats_with_tail"],
        "_total_beats": score["_total_beats"],
        "tracks": [adapter_tr],
    }
    write_score_midi(mid_path, view, ref_bpm=score["bpm"], for_soundfont=True, fixed_channel=ch)
    cmd = [fluidsynth_bin, "-ni", "-R0", "-C0", "-g", "1.0", "-r", str(sr), "-O", "float", "-T", "wav",
           "-F", str(wav_path), sf2_path, str(mid_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0 or not wav_path.exists():
        raise RuntimeError(f"FluidSynth failed on track '{track['name']}': {proc.stderr[-400:]}")
    audio, file_sr = sf.read(str(wav_path), dtype="float64", always_2d=True)
    audio = _fit_length(audio, n_samples)
    return audio


def _render_synth_track(track: dict, score: dict) -> np.ndarray:
    sr = int(score["sample_rate"])
    n_samples = int(round(score["duration_sec"] * sr))
    out = np.zeros((n_samples, 2), dtype=np.float64)
    is_drum = track["is_drum"]
    model = track["synth_model"]
    kit = track["kit"]
    cache = {}
    # Extend keyboard gates under CC64, stopping at pedal-up or same-key retrigger.
    gates = {}
    if model in ('piano', 'epiano', 'ep_bell') and track['sustain_secs']:
        next_hit = {}
        for n in reversed(track['notes']):
            off = n['sec'] + n['sec_dur']
            for down, up, *_ in track['sustain_secs']:
                if down <= off < up:
                    stop = min(up, next_hit.get(n['midi'], up))
                    gates[id(n)] = max(n['sec_dur'], stop - n['sec'])
                    break
            next_hit[n['midi']] = n['sec']

    for idx, n in enumerate(track["notes"]):
        start = int(round(n["sec"] * sr))
        if start >= n_samples:
            continue
        dur_s = float(gates.get(id(n), n['sec_dur']))
        vel = float(n.get("vel", 0.8))
        pitch = int(n["midi"])
        if is_drum:
            voice = n.get("voice")
            if not voice:
                _, _, voice = resolve_drum(n.get("drum", pitch))
            p_pitch = n.get("pitch", pitch)
            key = ("drum", voice, kit, round(vel * 20), int(p_pitch), round(dur_s * 20))
            if key not in cache:
                cache[key] = synth.synth_drum(voice, kit, vel, sr, pitch=int(p_pitch),
                                              dur_sec=dur_s if voice in ("drum_timpani", "drum_taiko", "kick_808") else None)
            wave_use = cache[key]
        else:
            bend = n.get("bend", 0.0)
            slide = str(n.get("slide_to", ""))
            palm = bool(n.get("palm_mute", False)) or n.get("articulation") in ("mute", "palm_mute")
            key = (model, pitch, round(dur_s * 200), round(vel * 64), round(float(bend), 2), slide, palm,
                   n.get('release'), n.get('detune_cents'), n.get('bend_portion'), n.get('slide_portion'),
                   n.get("vibrato") if isinstance(n.get("vibrato"), (int, float)) else str(n.get("vibrato")))
            if key not in cache:
                cache[key] = synth.synth_note(model, pitch, dur_s, vel, sr, n)
            wave_use = cache[key]
            if len(cache) > 128:
                cache.pop(next(iter(cache)))

        if wave_use.ndim == 1:
            end = min(n_samples, start + len(wave_use))
            seg = wave_use[:end - start]
            out[end - len(seg):end, 0] += seg * 0.7071
            out[end - len(seg):end, 1] += seg * 0.7071
        else:
            end = min(n_samples, start + len(wave_use))
            seg = wave_use[:end - start]
            out[start:end] += seg
    return np.nan_to_num(out)


def _process_track_fx(stereo: np.ndarray, track: dict, sr: int) -> np.ndarray:
    y = stereo
    if track.get("amp") and (track.get("_engine_used") == "synth" or track.get("amp_explicit")):
        y = fx.amp_process(y, resolve_amp(track["amp"]), sr)
        rms_a = _active_rms(y, sr)
        if rms_a > 1e-5:
            y = y * min(0.095 / rms_a, 5.0)
    # Pre-gain conservative ceiling to avoid overloading nonlinear FX
    pk = float(np.max(np.abs(y))) if y.size else 0.0
    if pk > 1.5:
        y = y * (1.5 / pk)
    y = fx.apply_eq(y, track.get("eq"), sr)
    if track.get("chorus", 0.0) > 0.01:
        y = fx.chorus(y, rate=0.75, depth_ms=4.5, mix=min(0.85, track["chorus"] * 0.75), sr=sr)
    # Compressor per track (amount 0..1)
    comp = float(track.get("compressor", 0.0))
    if comp > 0.02:
        y = fx.compress(y, threshold_db=-18.0, ratio=2.5 + 3.0 * comp, attack_ms=8.0, release_ms=120.0,
                        makeup_db=3.0 * comp, sr=sr, mix=min(1.0, comp))
    if track.get("is_drum") and track.get("kit") == "lofi" and track.get("_engine_used") == "synth":
        y = fx.apply_eq(y, {"low_cut": 45, "high_cut": 5600, "high": -4.0}, sr)
        y = np.tanh(y * 1.5) / math.tanh(1.5) * 0.85
    gain = fx.db_to_lin(track["gain_db"])
    angle = (float(np.clip(track["pan"], -1, 1)) + 1.0) * math.pi * 0.25
    gl, gr = math.cos(angle) * math.sqrt(2.0), math.sin(angle) * math.sqrt(2.0)
    # Both backends render at center. Apply the track fader and pan only once.
    y = np.column_stack([y[:, 0] * gl * gain, y[:, 1] * gr * gain])
    if track.get("width", 1.0) != 1.0:
        y = fx.stereo_width(y, float(track["width"]))
    return y


def _make_room(audio, windows, depth_db, sr):
    """Smooth, shallow dips with 40 ms lookahead and 260 ms recovery. In-place on stereo stem."""
    floor = fx.db_to_lin(-depth_db)
    for start, end in windows:
        a = min(len(audio), round(start*sr))
        b = min(len(audio), round(end*sr))
        lo, hi = max(0, a-round(0.04*sr)), min(len(audio), b+round(0.26*sr))
        audio[lo:a] *= np.linspace(1, floor, a-lo, endpoint=False)[:, None]
        audio[a:b] *= floor
        audio[b:hi] *= np.linspace(floor, 1, hi-b, endpoint=False)[:, None]


def render_score(score_in: dict, out_dir: str | Path, formats=("mp3", "wav"), stems: bool = False,
                 engine_override: str | None = None, soundfont: str | None = None,
                 make_preview_html: bool = True, keep_workdir: bool = False) -> dict:
    t_start = time.time()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    compiled = compile_score(score_in)
    attach_tempo_map(compiled, score_in)
    sr = int(compiled["sample_rate"])
    n_samples = int(round(compiled["duration_sec"] * sr))

    env = environment_info(soundfont)
    # Determine solo handling
    any_solo = any(t.get("solo") for t in compiled["tracks"])

    # Assign SF2 channels (avoid ch9 for tonal)
    tonal_channels = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15]
    tonal_idx = 0
    tasks = []
    for i, tr in enumerate(compiled["tracks"]):
        tr["_skip"] = tr.get("mute", False) or (any_solo and not tr.get("solo"))
        if tr["_skip"]:
            continue
        req = engine_override or tr.get("engine_req", "auto")
        want_sf2 = False
        if req == "synth":
            want_sf2 = False
        elif req == "sf2":
            want_sf2 = True
        else:  # auto
            if not env["sf2_ready"]:
                want_sf2 = False
            else:
                # Presets marked engine='synth' use our analog synth even when SF2 is present
                preset_engine_hint = "sf2"
                try:
                    from .presets import INSTRUMENTS
                    preset_engine_hint = INSTRUMENTS.get(tr["instrument"], {}).get("engine", "auto")
                except Exception:
                    pass
                want_sf2 = preset_engine_hint != "synth"
        if want_sf2 and not env["sf2_ready"]:
            want_sf2 = False
        ch = 9 if tr["is_drum"] else tonal_channels[tonal_idx % len(tonal_channels)]
        if not tr["is_drum"]:
            tonal_idx += 1
        tasks.append((tr, want_sf2, ch))

    warnings = []
    track_results = {}
    fluidsynth_bin = env["fluidsynth"]
    sf2_path = env["soundfont"]
    work_tmp = Path(tempfile.mkdtemp(prefix="ams_render_"))
    try:
        def run_one(item):
            tr, want_sf2, ch = item
            used = "synth"
            if want_sf2:
                try:
                    raw = _render_sf2_track(tr, compiled, sf2_path, fluidsynth_bin, work_tmp, ch)
                    norm_rms = 0.15 if tr["is_drum"] else 0.13
                    raw_n, ok = _normalize_stem(raw, sr, norm_rms)
                    if ok:
                        used = "sf2"
                        return tr, raw_n, used
                    warnings.append(f"轨道「{tr['name']}」SoundFont 渲染几乎无声，已自动切换到内置合成器。")
                except Exception as e:
                    warnings.append(f"轨道「{tr['name']}」FluidSynth 渲染异常（{e}），已切换到内置合成器。")
            raw = _render_synth_track(tr, compiled)
            norm_rms = 0.13 if tr["is_drum"] else 0.115
            raw_n, _ = _normalize_stem(raw, sr, norm_rms)
            return tr, raw_n, used

        max_workers = min(4, max(1, os.cpu_count() or 2)) if len(tasks) > 1 else 1
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
            futs = [ex.submit(run_one, item) for item in tasks]
            for fut in concurrent.futures.as_completed(futs):
                tr, raw_n, used = fut.result()
                tr["_engine_used"] = used
                track_results[id(tr)] = raw_n
    finally:
        if not keep_workdir:
            shutil.rmtree(work_tmp, ignore_errors=True)

    # Sidechain key from all unmuted kick events
    kick_seconds = []
    for tr in compiled["tracks"]:
        if tr.get("_skip") or not tr["is_drum"]:
            continue
        for n in tr["notes"]:
            dn = str(n.get("drum", ""))
            if dn in ("kick", "kick_2", "808_kick", "909_kick") or n["midi"] in (35, 36):
                kick_seconds.append(float(n["sec"]))
    kick_seconds.sort()
    duck_env = fx.kick_duck_curve(n_samples, kick_seconds, sr, depth_db=5.5) if kick_seconds else np.ones(n_samples)

    dry_sum = np.zeros((n_samples, 2))
    rev_send_sum = np.zeros((n_samples, 2))
    del_send_sum = np.zeros((n_samples, 2))
    stems_dir = out_dir / "stems"
    if stems:
        stems_dir.mkdir(exist_ok=True)
    stem_lufs = {}
    rendered_track_infos = []
    master_cfg = compiled["master"]
    windows = lead_windows(compiled['tracks'])

    for i, tr in enumerate(compiled["tracks"]):
        if tr.get("_skip"):
            continue
        raw_n = track_results.pop(id(tr))
        processed = _process_track_fx(raw_n, tr, sr)
        if tr.get('duck_db', 0) > 0:
            _make_room(processed, windows, tr['duck_db'], sr)
        sidechain_amt = float(tr.get("sidechain", 0.0))
        if sidechain_amt > 0.01 and kick_seconds:
            local_duck = 1.0 - (1.0 - duck_env) * min(1.0, sidechain_amt * 1.6)
            processed = processed * local_duck[:, None]
        pk = float(np.max(np.abs(processed))) if processed.size else 0.0
        if pk > 2.0:
            processed *= 2.0 / pk
        dry_sum += processed
        rev_send_sum += processed * float(tr.get("reverb", 0.2))
        del_send_sum += processed * float(tr.get("delay", 0.0))

        if stems:
            sname = f"{i+1:02d}_" + (re.sub(r"[^\w\-]+", "_", tr["name"], flags=re.UNICODE)[:40] or f"track{i+1}") + ".wav"
            stem_path = stems_dir / sname
            peak_s = max(1e-6, float(np.max(np.abs(processed))))
            write_s = processed * min(1.0, 0.98 / peak_s)
            sf.write(str(stem_path), write_s, sr, subtype="PCM_24")
        stem_lufs[tr["name"]] = round(fx.lufs_integrated(processed, sr), 2)
        rendered_track_infos.append({
            "name": tr["name"], "instrument": tr["instrument"], "engine": tr.get("_engine_used"),
            "is_drum": tr["is_drum"], "note_count": tr["note_count"], "gain_db": tr["gain_db"],
            "lufs": stem_lufs[tr["name"]], "role": tr['role'],
            "balance_db": tr.get('balance_db', 0), "duck_db": tr.get('duck_db', 0),
        })

    # Shared FX buses (reverb + tempo-synced ping-pong delay)
    # Keep sub-bass and low midrange out of the room and the feedback loop.
    rev_in = fx.apply_eq(rev_send_sum, {'low_cut': 150, 'high_cut': 9500}, sr)
    if float(np.max(np.abs(rev_in))) > 1e-7:
        wet_rev = fx.reverb_send(rev_in, room_size=master_cfg["reverb_size"], damping=master_cfg["reverb_damping"],
                                 predelay_ms=master_cfg["reverb_predelay_ms"], sr=sr) * 4.2
        wet_rev = _fit_length(wet_rev, n_samples)
    else:
        wet_rev = np.zeros((n_samples, 2))

    delay_time_sec = master_cfg["delay_beats"] * 60.0 / float(compiled["bpm"])
    if float(np.max(np.abs(del_send_sum))) > 1e-7:
        delay_in = fx.apply_eq(del_send_sum, {'low_cut': 180, 'high_cut': 7400}, sr)
        wet_del = fx.delay_send(delay_in, delay_time_sec, feedback=master_cfg["delay_feedback"], sr=sr) * 0.72
        wet_del = _fit_length(wet_del, n_samples)
    else:
        wet_del = np.zeros((n_samples, 2))

    mix = dry_sum + wet_rev + wet_del
    # Remove sub-sonic rumble on master bus
    mix = fx.apply_eq(mix, {"low_cut": 24, "air": master_cfg.get("air_db", 1.2)}, sr)

    # Master glue compression & tape warmth
    glue = master_cfg["glue_compressor"]
    if glue > 0.01:
        mix = fx.compress(mix, threshold_db=-15.0, ratio=2.4, attack_ms=18.0, release_ms=180.0,
                          makeup_db=1.5 * glue, sr=sr, mix=glue)
    sat = master_cfg["tape_saturation"]
    if sat > 0.01:
        driven = np.tanh(mix * (1.0 + 1.2 * sat)) / np.tanh(1.0 + 1.2 * sat)
        mix = mix * (1.0 - sat) + driven * (sat * 0.9 + 0.1)
    mix = fx.stereo_width(mix, master_cfg["stereo_width"])
    if master_cfg.get("vinyl_noise", 0.0) > 0:
        mix = fx.vinyl_texture(mix, master_cfg["vinyl_noise"], sr)
    mix = fx.fades(mix, master_cfg["fade_in"], master_cfg["fade_out"], sr)

    # Loudness normalization + true-peak limiting loop
    target_lufs = master_cfg["target_lufs"]
    ceiling_db = master_cfg["ceiling_db"]
    for _ in range(3):
        cur_lufs = fx.lufs_integrated(mix, sr)
        gain_db = target_lufs - cur_lufs
        mix = mix * fx.db_to_lin(gain_db)
        mix = fx.limit(mix, ceiling_db=ceiling_db, sr=sr)
        mix = fx.fades(mix, min(0.05, master_cfg["fade_in"]), master_cfg["fade_out"], sr)
        after_lufs = fx.lufs_integrated(mix, sr)
        if abs(after_lufs - target_lufs) < 0.25:
            break

    # Audio exports
    files = {}
    formats = [f.lower() for f in formats]
    if "wav" in formats:
        wav_path = out_dir / "mix.wav"
        sf.write(str(wav_path), mix, sr, subtype="PCM_24")
        files["wav"] = str(wav_path)
    if "mp3" in formats:
        mp3_path = out_dir / "mix.mp3"
        if env["ffmpeg"]:
            tmp_wav = files.get("wav") or _write_temp_wav(mix, sr, out_dir)
            subprocess.run([env["ffmpeg"], "-y", "-hide_banner", "-loglevel", "error", "-i",
                            tmp_wav, "-codec:a", "libmp3lame",
                            "-b:a", "256k", str(mp3_path)], check=True, timeout=120)
            if tmp_wav != files.get("wav") and os.path.exists(tmp_wav):
                os.remove(tmp_wav)
            files["mp3"] = str(mp3_path)
        else:
            warnings.append("未找到 ffmpeg，跳过 MP3 导出。")
    if "flac" in formats:
        flac_path = out_dir / "mix.flac"
        sf.write(str(flac_path), mix, sr, subtype="PCM_24", format="FLAC")
        files["flac"] = str(flac_path)

    # Multitrack MIDI export (real beat ticks + tempo map)
    mid_path = out_dir / "score.mid"
    tr_adapters = []
    for tr in compiled["tracks"]:
        tr_adapters.append({
            "name": tr["name"], "program": tr["program"], "bank": tr["bank"],
            "gain_db": tr["gain_db"], "pan": tr["pan"], "reverb": tr["reverb"],
            "_compiled_notes": tr["notes"], "_is_drum": tr["is_drum"], "_sustain_secs": tr["sustain_secs"],
        })
    midi_view = {
        "bpm": compiled["bpm"], "time_signature": compiled["time_signature"],
        "tempo_map": score_in.get("tempo_map") or [],
        "_total_beats": compiled["_total_beats"], "_total_beats_with_tail": compiled["_total_beats_with_tail"],
        "tracks": tr_adapters,
    }
    write_score_midi(mid_path, midi_view, ref_bpm=compiled["bpm"], for_soundfont=False, fixed_channel=None)
    files["midi"] = str(mid_path)

    # Save source score JSON and normalized compiled score summary
    src_json = out_dir / "score.json"
    src_json.write_text(json.dumps(score_in, ensure_ascii=False, indent=2), encoding="utf-8")
    files["score_json"] = str(src_json)

    # Analysis
    audio_analysis = analyze_audio(mix, sr, target_lufs)
    score_issues = validate_score(score_in, compiled)
    stem_issues = analyze_stem_levels(stem_lufs)
    all_diag = audio_analysis["diagnostics"] + score_issues + stem_issues + [
        {"severity": "info", "message": w} for w in warnings
    ]
    analysis_report = {
        "title": compiled["title"], "bpm": compiled["bpm"], "key": compiled["key"],
        "time_signature": compiled["time_signature"], "target_lufs": target_lufs,
        "engines_available": env,
        "audio": audio_analysis,
        "tracks": rendered_track_infos,
        "diagnostics": all_diag,
        "render_seconds": round(time.time() - t_start, 2),
    }
    ana_path = out_dir / "analysis.json"
    ana_path.write_text(json.dumps(analysis_report, ensure_ascii=False, indent=2), encoding="utf-8")
    files["analysis"] = str(ana_path)

    if make_preview_html:
        from .html_player import write_preview_html
        html_path = out_dir / "preview.html"
        tmp_audio = None
        if files.get("mp3"):
            audio_for_html = files["mp3"]
        else:
            tmp_audio = _write_temp_wav(mix, sr, out_dir, suffix="preview_src.wav")
            audio_for_html = tmp_audio
        write_preview_html(html_path, audio_for_html, compiled, analysis_report)
        if tmp_audio and os.path.exists(tmp_audio):
            os.remove(tmp_audio)
        files["preview_html"] = str(html_path)

    if stems:
        files["stems_dir"] = str(stems_dir)
    return {"out_dir": str(out_dir), "files": files, "analysis": analysis_report, "warnings": warnings,
            "duration_sec": compiled["duration_sec"]}


def _write_temp_wav(mix: np.ndarray, sr: int, out_dir: Path, suffix: str = "mix_tmp.wav") -> str:
    p = out_dir / suffix
    sf.write(str(p), mix, sr, subtype="PCM_24")
    return str(p)


def import_midi_to_score(midi_path: str, bpm_hint: float = 120.0, key_hint: str = "C major") -> dict:
    return read_midi(midi_path, key_hint=key_hint, bpm_fallback=bpm_hint)

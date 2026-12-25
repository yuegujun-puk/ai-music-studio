#!/usr/bin/env python3
"""AI Music Studio CLI — compose, render, analyze, validate and import pure instrumental music."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from studio.renderer import render_score, environment_info, import_midi_to_score  # noqa: E402
from studio.compiler import compile_score  # noqa: E402
from studio.analyze import analyze_audio, validate_score  # noqa: E402
from studio.presets import INSTRUMENTS, DRUM_VOICES, DRUM_KITS, AMP_MODELS  # noqa: E402


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_render(args):
    score = _load_json(args.score)
    formats = tuple(f.strip().lower() for f in args.formats.split(",") if f.strip())
    result = render_score(
        score, args.out_dir, formats=formats, stems=args.stems,
        engine_override=(args.engine if args.engine != "auto" else None),
        soundfont=args.soundfont, make_preview_html=not args.no_preview,
    )
    print(json.dumps({
        "ok": True,
        "out_dir": result["out_dir"],
        "duration_sec": result["duration_sec"],
        "files": result["files"],
        "lufs": result["analysis"]["audio"]["integrated_lufs"],
        "true_peak_dbtp": result["analysis"]["audio"]["true_peak_dbtp"],
        "engines": {t["name"]: t["engine"] for t in result["analysis"]["tracks"]},
        "render_seconds": result["analysis"]["render_seconds"],
        "diagnostics": [d["message"] for d in result["analysis"]["diagnostics"] if d["severity"] != "ok"],
    }, ensure_ascii=False, indent=2))


def cmd_analyze(args):
    import soundfile as sf
    import numpy as np
    p = Path(args.audio)
    try:
        data, sr = sf.read(str(p), dtype="float64", always_2d=True)
    except Exception:
        import subprocess, tempfile
        tmp = Path(tempfile.gettempdir()) / f"ams_analyze_{p.stem}.wav"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(p), str(tmp)], check=True)
        data, sr = sf.read(str(tmp), dtype="float64", always_2d=True)
        tmp.unlink(missing_ok=True)
    res = analyze_audio(data, sr, args.target_lufs)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_validate(args):
    score = _load_json(args.score)
    try:
        compiled = compile_score(score)
        issues = validate_score(score, compiled)
        print(json.dumps({"valid": True, "tracks": len(compiled["tracks"]), "duration_sec": compiled["duration_sec"],
                          "issues": issues}, ensure_ascii=False, indent=2))
    except Exception as e:
        print(json.dumps({"valid": False, "error": str(e)}, ensure_ascii=False, indent=2))
        sys.exit(1)


def cmd_instruments(args):
    q = (args.filter or "").lower()
    if args.category:
        items = {k: v for k, v in INSTRUMENTS.items() if v["category"] == args.category}
    else:
        items = INSTRUMENTS
    if q:
        items = {k: v for k, v in items.items() if q in k.lower() or q in v["desc"].lower() or q in v.get("category", "").lower()}
    print("=== 乐器音色预设 (instrument 字段填写左侧键名) ===")
    for k, v in items.items():
        amp_info = f", 默认音箱: {v['defaults'].get('amp')}" if v["defaults"].get("amp") else ""
        print(f"  {k:24s} GM={v['program']:3d}  synth={v['synth']:16s} {v['desc']}{amp_info}")
    if args.drums or args.all:
        print("\n=== 鼓组乐器名 (drums pattern 字典的键) ===")
        for k, (gm, voice, desc) in DRUM_VOICES.items():
            print(f"  {k:20s} GM={gm:3d}  synth_voice={voice:14s} {desc}")
        print("\n=== 鼓组 Kits (kit 字段或 instrument='drumkit.xxx') ===")
        for k, v in DRUM_KITS.items():
            print(f"  {k:22s} GM bank={v['bank']} prog={v['program']:2d}  {v['desc']}")
    if args.amps or args.all:
        print("\n=== 电吉他/贝斯音箱模拟 (amp 字段) ===")
        for k, v in AMP_MODELS.items():
            if v:
                print(f"  {k:14s} drive={v['drive']:4.1f}  cab={v['cab']}")
    if not args.drums and not args.amps and not args.all:
        print("\n提示：加 --all 查看鼓组、鼓件和音箱列表；或用 --category guitar|bass|piano|synth|pad|strings 过滤。")


def cmd_import_midi(args):
    score = import_midi_to_score(args.midi, bpm_hint=args.bpm, key_hint=args.key)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(score, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ok": True, "out": args.out, "bpm": score["bpm"], "tracks": len(score["tracks"]),
                      "total_notes": sum(len(t.get("notes", t.get("drum_notes", []))) for t in score["tracks"])},
                     ensure_ascii=False, indent=2))


def cmd_demo(args):
    tmpl_dir = Path(__file__).resolve().parent.parent / "templates"
    if args.list or not args.style:
        names = sorted(p.stem for p in tmpl_dir.glob("*.json"))
        print("可用内置曲谱模板（加 --style 名称渲染，或直接修改模板 JSON 二次创作）：")
        for n in names:
            t = _load_json(str(tmpl_dir / f"{n}.json"))
            print(f"  {n:24s} {t.get('title','')}  BPM={t.get('bpm')}  key={t.get('key')}  轨数={len(t.get('tracks',[]))}")
        if not args.style:
            return
    style = args.style
    tpath = tmpl_dir / f"{style}.json"
    if not tpath.exists():
        print(f"未找到模板 {style}，运行 --list 查看可用模板", file=sys.stderr)
        sys.exit(1)
    score = _load_json(str(tpath))
    if args.bpm:
        score["bpm"] = args.bpm
    formats = tuple(f.strip().lower() for f in args.formats.split(",") if f.strip())
    out = args.out_dir or str(Path.cwd() / f"demo_{style}")
    result = render_score(score, out, formats=formats, stems=args.stems, soundfont=args.soundfont)
    print(json.dumps({"ok": True, "out_dir": result["out_dir"], "files": result["files"],
                      "lufs": result["analysis"]["audio"]["integrated_lufs"],
                      "duration_sec": result["duration_sec"]}, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser(prog="music_studio.py", description="AI Music Studio — 纯音乐作曲与多轨编曲混音工具箱")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("render", help="渲染乐谱 JSON 为 WAV/MP3/FLAC + 多轨 MIDI + 分析 + HTML 播放器")
    p.add_argument("score", help="乐谱 JSON 文件路径")
    p.add_argument("-o", "--out-dir", required=True, help="输出目录")
    p.add_argument("--formats", default="mp3,wav", help="导出格式，逗号分隔: mp3,wav,flac（默认 mp3,wav）")
    p.add_argument("--stems", action="store_true", help="导出每条音轨的独立分轨 WAV 到 stems/")
    p.add_argument("--engine", choices=["auto", "sf2", "synth"], default="auto", help="强制全局音源引擎（默认 auto 混合）")
    p.add_argument("--soundfont", default=None, help="指定 .sf2 SoundFont 文件路径")
    p.add_argument("--no-preview", action="store_true", help="不生成内嵌播放器的 preview.html")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("analyze", help="分析音频响度/峰值/频谱/相位/动态范围")
    p.add_argument("audio", help="音频文件路径（wav/mp3/flac）")
    p.add_argument("--target-lufs", type=float, default=None)
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("validate", help="渲染前检查乐谱语法、音域与声部问题")
    p.add_argument("score", help="乐谱 JSON 路径")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("instruments", help="列出可用乐器音色、鼓组、鼓件与音箱模拟")
    p.add_argument("--filter", default=None, help="按名称或中英文描述关键词过滤")
    p.add_argument("--category", default=None, help="按类别过滤: piano,guitar,bass,strings,brass,woodwind,organ,ethnic,synth,pad,fx,mallet,percussion")
    p.add_argument("--drums", action="store_true", help="同时列出鼓件和鼓组")
    p.add_argument("--amps", action="store_true", help="同时列出音箱模型")
    p.add_argument("--all", action="store_true", help="列出全部")
    p.set_defaults(func=cmd_instruments)

    p = sub.add_parser("import-midi", help="把外部 MIDI 文件转成可编辑的乐谱 JSON")
    p.add_argument("midi", help="输入 .mid 文件")
    p.add_argument("-o", "--out", required=True, help="输出乐谱 JSON 路径")
    p.add_argument("--bpm", type=float, default=120.0, help="默认 BPM（MIDI 无时钟信息时使用）")
    p.add_argument("--key", default="C major", help="调式提示，用于后续罗马数字编曲")
    p.set_defaults(func=cmd_import_midi)

    p = sub.add_parser("demo", help="渲染内置参考曲谱模板")
    p.add_argument("--style", default=None, help="模板名")
    p.add_argument("--list", action="store_true", help="列出内置模板")
    p.add_argument("--out-dir", default=None, help="输出目录")
    p.add_argument("--formats", default="mp3,wav")
    p.add_argument("--bpm", type=float, default=None)
    p.add_argument("--stems", action="store_true")
    p.add_argument("--soundfont", default=None)
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("env", help="检查运行环境（FluidSynth、SoundFont、ffmpeg、numba）")
    p.set_defaults(func=lambda a: print(json.dumps(environment_info(), ensure_ascii=False, indent=2)))

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

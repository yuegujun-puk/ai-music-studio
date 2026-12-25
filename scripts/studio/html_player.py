"""Generate a self-contained interactive HTML music player with piano-roll and drum lane."""
from __future__ import annotations

import base64
import json
from pathlib import Path

PALETTE = ["#ff5d8f", "#4cc9f0", "#ffd166", "#9b5de5", "#06d6a0", "#ff8c42", "#f15bb5", "#00bbf9",
           "#80ed99", "#c77dff", "#fb6f92", "#4ea8de"]


def write_preview_html(html_path: str | Path, audio_path: str | Path, compiled: dict, analysis: dict) -> Path:
    html_path = Path(html_path)
    audio_path = Path(audio_path)
    ext = audio_path.suffix.lower()
    mime = "audio/mpeg" if ext == ".mp3" else ("audio/wav" if ext == ".wav" else "audio/flac")
    b64 = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    data_uri = f"data:{mime};base64,{b64}"

    tracks_meta = []
    events_tonal = []
    events_drum = []
    bpb = compiled.get("beats_per_bar", 4.0)
    tempo = compiled.get("_tempo_map_obj")
    dur_sec = compiled["duration_sec"]

    for ti, tr in enumerate(compiled["tracks"]):
        color = PALETTE[ti % len(PALETTE)]
        tracks_meta.append({
            "name": tr["name"], "instrument": tr["instrument"], "color": color,
            "isDrum": tr["is_drum"], "engine": tr.get("_engine_used", "auto"), "notes": tr["note_count"],
        })
        for n in tr["notes"]:
            s0 = round(n["sec"], 4)
            sd = round(max(0.03, min(n["sec_dur"], 4.0)), 4)
            if tr["is_drum"]:
                voice = str(n.get("drum", "kick"))
                events_drum.append([s0, voice, round(n["vel"], 2), ti])
            else:
                events_tonal.append([s0, sd, int(n["midi"]), ti, round(n["vel"], 2)])

    events_tonal.sort(key=lambda x: x[0])
    events_drum.sort(key=lambda x: x[0])
    # Cap embedded events for ultra-dense pieces to keep HTML snappy (keep all under 40k)
    note_cap = 40000
    if len(events_tonal) > note_cap:
        step = len(events_tonal) // note_cap + 1
        events_tonal = events_tonal[::step]
    if len(events_drum) > 20000:
        step = len(events_drum) // 20000 + 1
        events_drum = events_drum[::step]

    # Beat marker times for grid (every beat)
    grid_beats_sec = []
    if tempo is not None:
        total_b = int(compiled["total_beats"] + 8)
        for b in range(total_b + 1):
            grid_beats_sec.append(round(tempo.beat_to_sec(b), 4))
    else:
        spb = 60.0 / float(compiled["bpm"])
        total_b = int(dur_sec / spb) + 1
        grid_beats_sec = [round(i * spb, 4) for i in range(total_b)]

    tonal_pitches = [e[2] for e in events_tonal] or [48, 72]
    lo_m = max(21, min(tonal_pitches) - 2)
    hi_m = min(108, max(tonal_pitches) + 2)

    drum_groups = {}
    for s, v, vel, ti in events_drum:
        drum_groups[v] = drum_groups.get(v, 0) + 1
    top_drums = [k for k, _ in sorted(drum_groups.items(), key=lambda x: -x[1])[:6]]
    if not top_drums:
        top_drums = ["kick"]

    audio_analysis = analysis.get("audio", {})
    payload = {
        "title": compiled["title"], "artist": compiled.get("artist", "AI Music Studio"),
        "bpm": compiled["bpm"], "key": compiled.get("key") or "-", "ts": "/".join(map(str, compiled.get("time_signature", [4, 4]))),
        "duration": dur_sec, "bpmValue": float(compiled["bpm"]), "bpb": bpb,
        "lufs": audio_analysis.get("integrated_lufs", "-"), "truePeak": audio_analysis.get("true_peak_dbtp", "-"),
        "tracks": tracks_meta, "notes": events_tonal, "drums": events_drum,
        "topDrums": top_drums, "sections": compiled.get("sections", []),
        "gridSec": grid_beats_sec, "loMidi": lo_m, "hiMidi": hi_m, "totalBeats": round(compiled["total_beats"], 2),
    }

    template = _HTML_TEMPLATE
    html = template.replace("__AUDIO_URI__", data_uri).replace("__PAYLOAD_JSON__", json.dumps(payload, ensure_ascii=False))
    html_path.write_text(html, encoding="utf-8")
    return html_path


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Music Studio · 纯音乐作品播放器</title>
<style>
:root{--bg:#0b0e17;--panel:#131827;--panel2:#1a2136;--text:#eef2ff;--muted:#8f9bb3;--accent:#4cc9f0;--pink:#ff5d8f;}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 80% -10%,rgba(76,201,240,.14),transparent),radial-gradient(900px 500px at 0% 0%,rgba(255,93,143,.12),transparent),var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;min-height:100vh;}
.wrap{max-width:1180px;margin:0 auto;padding:26px 20px 48px;}
.top{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:14px;margin-bottom:18px;}
.brand{font-size:12px;letter-spacing:2.5px;color:var(--accent);font-weight:700;text-transform:uppercase;}
h1{font-size:28px;margin:6px 0 4px;font-weight:800;letter-spacing:.5px;}
.sub{color:var(--muted);font-size:13px;}
.badges{display:flex;gap:8px;flex-wrap:wrap;}
.badge{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09);padding:6px 11px;border-radius:999px;font-size:12px;color:#cfd8ea;}
.card{background:linear-gradient(180deg,rgba(26,33,54,.9),rgba(19,24,39,.94));border:1px solid rgba(255,255,255,.08);border-radius:18px;box-shadow:0 20px 50px rgba(0,0,0,.35);overflow:hidden;}
.player-bar{display:flex;align-items:center;gap:16px;padding:18px 20px;border-bottom:1px solid rgba(255,255,255,.07);flex-wrap:wrap;}
.play-btn{width:58px;height:58px;border-radius:50%;border:none;background:linear-gradient(135deg,var(--accent),#9b5de5);color:#08101d;font-size:22px;font-weight:900;cursor:pointer;box-shadow:0 0 28px rgba(76,201,240,.35);transition:transform .12s;display:flex;align-items:center;justify-content:center;}
.play-btn:hover{transform:scale(1.05)}
.seek-wrap{flex:1;min-width:220px;}
input[type=range]{width:100%;accent-color:var(--accent);cursor:pointer;margin:4px 0;}
.times{display:flex;justify-content:space-between;font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums;}
.ctrl-group{display:flex;gap:6px;align-items:center;flex-wrap:wrap;}
.mini-btn{background:var(--panel2);color:#dfe7fa;border:1px solid rgba(255,255,255,.1);padding:6px 10px;border-radius:9px;font-size:12px;cursor:pointer;}
.mini-btn.active{background:rgba(76,201,240,.2);border-color:var(--accent);color:#fff;}
.vol{width:74px!important}
.canvas-box{position:relative;background:#0d1220;}
#spec{width:100%;height:62px;display:block;border-bottom:1px solid rgba(255,255,255,.05);}
#roll{width:100%;height:430px;display:block;}
.drum-head{font-size:12px;color:var(--muted);padding:8px 20px 0;display:flex;justify-content:space-between;}
.sections{padding:14px 20px;border-top:1px solid rgba(255,255,255,.07);display:flex;gap:8px;flex-wrap:wrap;}
.sec-btn{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);color:#d5def2;border-radius:8px;padding:6px 12px;font-size:12px;cursor:pointer;}
.sec-btn:hover{border-color:var(--accent);color:#fff}
.legend{display:flex;gap:8px;flex-wrap:wrap;padding:14px 20px 18px;}
.chip{display:flex;align-items:center;gap:8px;padding:7px 12px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:10px;font-size:12px;cursor:pointer;transition:opacity .15s,border-color .15s;}
.chip .dot{width:9px;height:9px;border-radius:50%;}
.chip.dim{opacity:.35}
.chip small{color:var(--muted)}
.meta-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin-top:18px;}
.panel{background:var(--panel);border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:16px 18px;}
.panel h3{margin:0 0 10px;font-size:14px;color:#dbe6ff;}
.panel p,.panel li{font-size:12.5px;color:#a8b4cd;line-height:1.65;}
.panel ul{margin:0;padding-left:18px;}
.kbd{font-family:monospace;background:rgba(255,255,255,.08);padding:1px 6px;border-radius:4px;font-size:11px;}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <div class="brand">AI Music Studio · 纯音乐作品</div>
      <h1 id="songTitle"></h1>
      <div class="sub" id="songSub"></div>
    </div>
    <div class="badges" id="badges"></div>
  </div>

  <div class="card">
    <div class="player-bar">
      <button class="play-btn" id="playBtn" title="播放/暂停 (Space)">▶</button>
      <div class="seek-wrap">
        <input type="range" id="seek" min="0" max="1000" value="0">
        <div class="times"><span id="curTime">00:00.0</span><span id="totTime">00:00.0</span></div>
      </div>
      <div class="ctrl-group" title="倍速不变调：扒 Solo 神器">
        <button class="mini-btn rate-btn" data-r="0.5">0.5×</button>
        <button class="mini-btn rate-btn" data-r="0.75">0.75×</button>
        <button class="mini-btn rate-btn active" data-r="1">1.0×</button>
        <button class="mini-btn rate-btn" data-r="1.25">1.25×</button>
        <button class="mini-btn" id="loopBtn">循环</button>
      </div>
      <div class="ctrl-group">
        <span style="font-size:12px;color:var(--muted)">音量</span>
        <input type="range" class="vol" id="vol" min="0" max="1" step="0.02" value="0.9">
      </div>
    </div>
    <div class="canvas-box">
      <canvas id="spec"></canvas>
      <canvas id="roll"></canvas>
    </div>
    <div class="drum-head"><span>↓ 上方：旋律与和声钢琴卷帘（滚动播放，发光竖线为当前时间）</span><span>↓ 下方：鼓组律动轨道</span></div>
    <div class="sections" id="sections"></div>
    <div class="legend" id="legend"></div>
  </div>

  <div class="meta-grid">
    <div class="panel">
      <h3>操作提示</h3>
      <p>按 <span class="kbd">Space</span> 播放/暂停，点击上方段落标签可跳转到 Intro / Chorus 等段落。点击乐器标签可单独高亮某条音轨的音符。倍速切换保持音高不变，适合慢速聆听吉他 Solo 与和声细节。</p>
    </div>
    <div class="panel">
      <h3>渲染与音频指标</h3>
      <ul id="techInfo"></ul>
    </div>
  </div>
</div>
<audio id="audio" src="__AUDIO_URI__" preload="auto"></audio>
<script>
const DATA = __PAYLOAD_JSON__;
const audio = document.getElementById('audio');
audio.volume = 0.9;
document.getElementById('songTitle').textContent = DATA.title;
document.getElementById('songSub').textContent = `${DATA.artist} · ${DATA.notes.length.toLocaleString()} 个旋律/和声音符 · ${DATA.drums.length.toLocaleString()} 次鼓击`;
document.getElementById('badges').innerHTML = [
  `♩ = ${DATA.bpm} BPM`, `调式 ${DATA.key}`, `拍号 ${DATA.ts}`, `${DATA.lufs} LUFS`, `峰值 ${DATA.truePeak} dBTP`
].map(t=>`<span class="badge">${t}</span>`).join('');

const fmt = s => { s=Math.max(0,s||0); const m=Math.floor(s/60); const sec=(s%60).toFixed(1).padStart(4,'0'); return `${String(m).padStart(2,'0')}:${sec}`; };
document.getElementById('totTime').textContent = fmt(DATA.duration);

let audioCtx = null, analyser = null, srcNode = null, specData = null;
function initAudioGraph(){
  if (audioCtx) { if (audioCtx.state === 'suspended') audioCtx.resume(); return; }
  try {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    srcNode = audioCtx.createMediaElementSource(audio);
    analyser = audioCtx.createAnalyser();
    analyser.fftSize = 256;
    specData = new Uint8Array(analyser.frequencyBinCount);
    srcNode.connect(analyser);
    analyser.connect(audioCtx.destination);
  } catch(e) { analyser = null; }
}

const playBtn = document.getElementById('playBtn');
let playing = false;
async function togglePlay(){
  initAudioGraph();
  if (audio.paused) { await audio.play(); } else { audio.pause(); }
}
playBtn.onclick = togglePlay;
audio.addEventListener('play', ()=>{ playing=true; playBtn.textContent='❚❚'; });
audio.addEventListener('pause', ()=>{ playing=false; playBtn.textContent='▶'; });
audio.addEventListener('ended', ()=>{ playing=false; playBtn.textContent='▶'; });
audio.addEventListener('loadedmetadata', ()=>{ if(isFinite(audio.duration) && audio.duration>0){ document.getElementById('totTime').textContent = fmt(audio.duration); }});

const seek = document.getElementById('seek');
seek.addEventListener('input', ()=>{ if(isFinite(audio.duration)) audio.currentTime = seek.value/1000 * audio.duration; });
document.getElementById('vol').addEventListener('input', e=>{ audio.volume = parseFloat(e.target.value); });

document.querySelectorAll('.rate-btn').forEach(b=>{
  b.onclick = ()=>{
    document.querySelectorAll('.rate-btn').forEach(x=>x.classList.remove('active'));
    b.classList.add('active');
    audio.playbackRate = parseFloat(b.dataset.r);
    audio.preservesPitch = true; audio.webkitPreservesPitch = true; audio.mozPreservesPitch = true;
  };
});
const loopBtn = document.getElementById('loopBtn');
loopBtn.onclick = ()=>{ audio.loop = !audio.loop; loopBtn.classList.toggle('active', audio.loop); };
window.addEventListener('keydown', e=>{ if(e.code==='Space' && e.target.tagName!=='INPUT'){ e.preventDefault(); togglePlay(); } });

// Sections
const secBox = document.getElementById('sections');
if (DATA.sections && DATA.sections.length){
  DATA.sections.forEach(s=>{
    const btn = document.createElement('button');
    btn.className='sec-btn';
    btn.textContent = `${s.name} · ${fmt(s.start_sec)}`;
    btn.onclick = ()=>{ audio.currentTime = s.start_sec; if(audio.paused) togglePlay(); };
    secBox.appendChild(btn);
  });
} else {
  secBox.innerHTML = '<span style="font-size:12px;color:var(--muted)">未标注段落标记 · 可直接拖动进度条定位</span>';
}

// Legend with highlight filter
let highlightTrack = -1;
const legend = document.getElementById('legend');
DATA.tracks.forEach((t, i)=>{
  const el = document.createElement('div');
  el.className = 'chip';
  el.innerHTML = `<span class="dot" style="background:${t.color}"></span><span>${t.name}</span><small>${t.instrument} · ${t.notes} 音</small>`;
  el.onclick = ()=>{
    highlightTrack = (highlightTrack === i) ? -1 : i;
    document.querySelectorAll('.chip').forEach((c, idx)=> c.classList.toggle('dim', highlightTrack>=0 && idx!==highlightTrack));
  };
  legend.appendChild(el);
});

document.getElementById('techInfo').innerHTML = [
  `总时长：${fmt(DATA.duration)}，集成响度：${DATA.lufs} LUFS，真峰值：${DATA.truePeak} dBTP`,
  ...DATA.tracks.map(t=>`${t.name}（${t.instrument}）：${t.engine==='sf2'?'SoundFont 采样音源':'内置物理/模拟合成器'} · ${t.notes} 音符`)
].map(t=>`<li>${t}</li>`).join('');

const roll = document.getElementById('roll');
const rctx = roll.getContext('2d');
const spec = document.getElementById('spec');
const sctx = spec.getContext('2d');
const dpr = Math.min(2, window.devicePixelRatio || 1);

function fitCanvas(c){
  const w = c.clientWidth;
  const h = parseInt(getComputedStyle(c).height);
  if (c.width !== Math.floor(w*dpr) || c.height !== Math.floor(h*dpr)){
    c.width = Math.floor(w*dpr); c.height = Math.floor(h*dpr);
  }
  return {w, h};
}

function drawSpec(){
  const {w, h} = fitCanvas(spec);
  sctx.setTransform(dpr,0,0,dpr,0,0);
  sctx.clearRect(0,0,w,h);
  const bars = 64;
  if (analyser && playing){
    analyser.getByteFrequencyData(specData);
  }
  const bw = w / bars;
  for(let i=0;i<bars;i++){
    let v;
    if (analyser && specData && playing){
      v = specData[Math.floor(i*specData.length/bars)] / 255;
    } else {
      v = 0.12 + 0.06*Math.sin(i*0.7 + audio.currentTime*2);
    }
    const bh = Math.max(2, v * (h - 10));
    const g = sctx.createLinearGradient(0, h-bh, 0, h);
    g.addColorStop(0, '#4cc9f0'); g.addColorStop(1, '#9b5de5');
    sctx.fillStyle = g;
    sctx.fillRect(i*bw+1, h-bh-2, bw-2, bh);
  }
}

const NOTE_NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'];
function drawRoll(){
  const {w, h} = fitCanvas(roll);
  rctx.setTransform(dpr,0,0,dpr,0,0);
  rctx.fillStyle = '#0d1220';
  rctx.fillRect(0,0,w,h);
  const now = audio.currentTime;
  const viewSpan = 12; // seconds visible
  const playX = w * 0.28;
  const pxPerSec = (w - playX - 20) / (viewSpan - viewSpan*0.28);
  const tStart = now - viewSpan*0.28;

  const drumH = 92;
  const tonalH = h - drumH - 8;
  const spanMidi = Math.max(12, DATA.hiMidi - DATA.loMidi);
  const yOfMidi = m => tonalH - ((m - DATA.loMidi)/spanMidi)*tonalH;

  // Beat & bar lines
  const spb = 60.0 / DATA.bpmValue;
  rctx.strokeStyle = 'rgba(255,255,255,0.045)';
  rctx.lineWidth = 1;
  for(const bt of DATA.gridSec){
    const x = playX + (bt - now)*pxPerSec;
    if(x<0||x>w) continue;
    const beatIdx = Math.round(bt / spb);
    rctx.strokeStyle = (beatIdx % Math.round(DATA.bpb))===0 ? 'rgba(76,201,240,0.16)' : 'rgba(255,255,255,0.04)';
    rctx.beginPath(); rctx.moveTo(x,0); rctx.lineTo(x,h); rctx.stroke();
  }
  // Piano key guides (C notes)
  rctx.font = '10px sans-serif';
  for(let m=DATA.loMidi; m<=DATA.hiMidi; m++){
    if(m % 12 === 0){
      const y = yOfMidi(m);
      rctx.strokeStyle = 'rgba(255,255,255,0.07)';
      rctx.beginPath(); rctx.moveTo(0,y); rctx.lineTo(w,y); rctx.stroke();
      rctx.fillStyle = 'rgba(255,255,255,0.22)';
      rctx.fillText('C'+Math.floor(m/12-1), 6, y-3);
    }
  }

  const colors = DATA.tracks.map(t=>t.color);
  for(const n of DATA.notes){
    const x = playX + (n[0] - now)*pxPerSec;
    const nw = Math.max(2.2, n[1]*pxPerSec - 1);
    if(x + nw < 0 || x > w) continue;
    const ti = n[3];
    if(highlightTrack >= 0 && ti !== highlightTrack) rctx.globalAlpha = 0.12;
    else rctx.globalAlpha = 0.88;
    const y = yOfMidi(n[2]);
    const nh = Math.max(3, (tonalH/spanMidi)*0.85);
    rctx.fillStyle = colors[ti % colors.length];
    rctx.beginPath();
    if(rctx.roundRect) rctx.roundRect(x, y-nh/2, nw, nh, 2); else rctx.rect(x, y-nh/2, nw, nh);
    rctx.fill();
  }
  rctx.globalAlpha = 1;

  // Drum lane
  const dy0 = tonalH + 10;
  rctx.fillStyle = 'rgba(255,255,255,0.025)';
  rctx.fillRect(0, dy0, w, drumH-10);
  rctx.fillStyle = 'rgba(255,255,255,0.28)';
  rctx.font = '10px sans-serif';
  const lanes = DATA.topDrums;
  const laneH = (drumH-14) / lanes.length;
  lanes.forEach((dn, li)=>{
    if(li%2===0){ rctx.fillStyle='rgba(255,255,255,0.02)'; rctx.fillRect(0, dy0+li*laneH, w, laneH); }
    rctx.fillStyle = 'rgba(255,255,255,0.38)';
    rctx.fillText(dn.slice(0,10), 6, dy0+li*laneH+laneH*0.75);
  });
  for(const d of DATA.drums){
    const li = lanes.indexOf(d[1]);
    if(li < 0) continue;
    const x = playX + (d[0] - now)*pxPerSec;
    if(x<-6||x>w) continue;
    const y = dy0 + li*laneH + laneH*0.5;
    rctx.globalAlpha = 0.45 + 0.55*d[2];
    rctx.fillStyle = colors[d[3] % colors.length];
    rctx.beginPath();
    rctx.arc(x, y, Math.max(2.2, Math.min(4.5, laneH*0.32)), 0, Math.PI*2);
    rctx.fill();
  }
  rctx.globalAlpha = 1;

  // Playhead
  const grad = rctx.createLinearGradient(playX-4,0,playX+4,0);
  grad.addColorStop(0,'rgba(255,93,143,0)'); grad.addColorStop(0.5,'#ff5d8f'); grad.addColorStop(1,'rgba(255,93,143,0)');
  rctx.fillStyle = grad; rctx.fillRect(playX-4,0,8,h);
  rctx.fillStyle = '#ff5d8f'; rctx.fillRect(playX-1,0,2,h);
}

function loop(){
  if(isFinite(audio.duration) && audio.duration > 0){
    seek.value = String(Math.round((audio.currentTime/audio.duration)*1000));
    document.getElementById('curTime').textContent = fmt(audio.currentTime);
  }
  drawSpec();
  drawRoll();
  requestAnimationFrame(loop);
}
loop();
</script>
</body>
</html>
"""

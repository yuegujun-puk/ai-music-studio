#!/usr/bin/env bash
# Install FluidSynth + GM SoundFont and Python audio dependencies (best-effort across platforms).
set -e
echo "== AI Music Studio dependency installer =="

if command -v apt-get >/dev/null 2>&1; then
  echo "Detected apt-get..."
  sudo apt-get update -qq || apt-get update -qq
  sudo apt-get install -y -qq fluidsynth fluid-soundfont-gm ffmpeg || apt-get install -y -qq fluidsynth fluid-soundfont-gm ffmpeg
elif command -v brew >/dev/null 2>&1; then
  brew install fluidsynth ffmpeg || true
  echo "On macOS you can place a .sf2 in /usr/local/share/soundfonts or pass --soundfont /path/to.sf2"
elif command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y fluidsynth ffmpeg || true
elif command -v pacman >/dev/null 2>&1; then
  sudo pacman -Sy --noconfirm fluidsynth ffmpeg || true
else
  echo "No known package manager found. Please install 'fluidsynth' and an SF2 SoundFont manually."
fi

python3 -m pip install --user numpy scipy soundfile numba 2>/dev/null || pip3 install numpy scipy soundfile numba 2>/dev/null || true
echo "Done. Check status with: python3 scripts/music_studio.py env"

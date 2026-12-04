#!/usr/bin/env bash
# Installs everything the template needs (FFmpeg + Chrome are expected on the machine).
set -e
pip install -q yt-dlp gdown faster-whisper "opencv-python-headless<5" numpy
npx --yes hyperframes@0.10.15 --version >/dev/null 2>&1 || true
ffmpeg -version | head -1

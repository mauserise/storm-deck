#!/usr/bin/env bash
# Finished frames and one sound file in, two films out: a 10-bit master and the file for watching. Sound goes to -14 LUFS, peak under -1 dBTP (two passes).
#   master.sh done/%04d.png sound.wav out/film [first_frame]
set -euo pipefail
FRAMES=$1; WAV=$2; OUT=$3; FIRST=${4:-1}; mkdir -p "$(dirname "$OUT")"
M=$(ffmpeg -hide_banner -nostats -i "$WAV" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
v() { echo "$M" | python3 -c "import json,sys; print(json.load(sys.stdin)['$1'])"; }
AF="loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true,aresample=48000"
IN=(-framerate 24 -start_number "$FIRST" -i "$FRAMES" -i "$WAV" -map 0:v -map 1:a -af "$AF" -shortest -color_primaries bt709 -color_trc bt709 -colorspace bt709 -vf scale=out_color_matrix=bt709)
ffmpeg -v error -y "${IN[@]}" -c:v libx265 -preset slow -crf 12 -pix_fmt yuv420p10le -x265-params log-level=error -tag:v hvc1 -c:a flac -strict -2 "${OUT}_master.mkv"
ffmpeg -v error -y "${IN[@]}" -c:v libx264 -preset slow -crf 14 -maxrate 25M -bufsize 50M -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 256k "$OUT.mp4"
ffmpeg -hide_banner -nostats -i "$OUT.mp4" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|Peak):" | tail -2
ls -la "$OUT.mp4" "${OUT}_master.mkv"

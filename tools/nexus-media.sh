#!/usr/bin/env bash
# Turns raw footage (headset capture or harness film) into Nexus-ready media in release/media/.
# Sizes from Nexus' own upload guidance (2026): gallery images 1920x1080 (16:9; the first one is the thumbnail),
# header about 1300x372 as JPG (the banner had a 400 KB cap). Videos go to Nexus as YouTube links.
#   tools/nexus-media.sh still  IN.mp4 SECONDS NAME            # 1920x1080 JPG frame, crop to fill
#   tools/nexus-media.sh header IN.mp4 SECONDS NAME [Y-SHIFT]  # 1300x372 JPG under 400 KB; Y-SHIFT moves the crop (-1..1)
#   tools/nexus-media.sh gif    IN.mp4 START DURATION NAME     # 960 wide, 15 fps, own palette, loops
#   tools/nexus-media.sh video  IN.mp4 START DURATION NAME     # 1920x1080 H.264 + AAC for YouTube
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/release/media"
mkdir -p "$OUT"
FILL="scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080"

still() { ffmpeg -v error -y -ss "$2" -i "$1" -frames:v 1 -vf "$FILL" -q:v 2 "$OUT/$3.jpg"; echo "$OUT/$3.jpg"; }

header() {
  local shift=${4:-0} q=2 file="$OUT/$3.jpg"
  local vf="scale=1300:-2:flags=lanczos,crop=1300:372:0:(ih-372)/2*(1+$shift)"
  while :; do
    ffmpeg -v error -y -ss "$2" -i "$1" -frames:v 1 -vf "$vf" -q:v "$q" "$file"
    [ "$(stat -c %s "$file")" -le 400000 ] || [ "$q" -ge 15 ] && break
    q=$((q + 1))
  done
  echo "$file ($(stat -c %s "$file") bytes, q $q)"
}

gif() {
  local vf="fps=15,scale=960:-2:flags=lanczos"
  ffmpeg -v error -y -ss "$2" -t "$3" -i "$1" \
    -filter_complex "$vf,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" \
    -loop 0 "$OUT/$4.gif"
  echo "$OUT/$4.gif ($(stat -c %s "$OUT/$4.gif") bytes)"
}

video() {
  ffmpeg -v error -y -ss "$2" -t "$3" -i "$1" -vf "$FILL" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
    -c:a aac -b:a 192k -movflags +faststart "$OUT/$4.mp4"
  echo "$OUT/$4.mp4"
}

cmd=${1:?usage: see the header of this script}
shift
case "$cmd" in
  still) still "$@" ;;
  header) header "$@" ;;
  gif) gif "$@" ;;
  video) video "$@" ;;
  *) echo "nexus-media: unknown command $cmd" >&2; exit 2 ;;
esac

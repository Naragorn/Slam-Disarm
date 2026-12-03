#!/usr/bin/env bash
# Turns raw footage (headset capture or harness film) into Nexus-ready media in release/media/.
# Sizes from Nexus' own upload guidance (2026): gallery images 1920x1080 (16:9; the first one is the thumbnail),
# header about 1300x372 as JPG (the banner had a 400 KB cap). Videos go to Nexus as YouTube links.
#   tools/nexus-media.sh still  IN.mp4 SECONDS NAME            # 1920x1080 JPG frame, crop to fill
#   tools/nexus-media.sh header IN.mp4 SECONDS NAME [Y-SHIFT]  # 1300x372 JPG under 400 KB; Y-SHIFT moves the crop (-1..1)
#   tools/nexus-media.sh gif    IN.mp4 START DURATION NAME     # 720 wide, 12 fps, own palette, loops
#   tools/nexus-media.sh video  IN.mp4 START DURATION NAME     # 1920x1080 H.264 + AAC for YouTube
#   tools/nexus-media.sh sheet  IN.mp4 [EVERY]                 # contact sheet, one frame every EVERY s (default 2) with its time
#   tools/nexus-media.sh batch  CUTS.tsv                       # every line of a cut list (release/nexus/cuts.tsv)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/release/media"
mkdir -p "$OUT"
FILL="scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080"

still() { ffmpeg -nostdin -v error -y -ss "$2" -i "$1" -frames:v 1 -vf "$FILL" -q:v 2 "$OUT/$3.jpg"; echo "$OUT/$3.jpg"; }

header() {
  local shift=${4:-0} q=2 file="$OUT/$3.jpg"
  local vf="scale=1300:-2:flags=lanczos,crop=1300:372:0:(ih-372)/2*(1+$shift)"
  while :; do
    ffmpeg -nostdin -v error -y -ss "$2" -i "$1" -frames:v 1 -vf "$vf" -q:v "$q" "$file"
    [ "$(stat -c %s "$file")" -le 400000 ] || [ "$q" -ge 15 ] && break
    q=$((q + 1))
  done
  echo "$file ($(stat -c %s "$file") bytes, q $q)"
}

gif() {
  local vf="fps=12,scale=720:-2:flags=lanczos"
  ffmpeg -nostdin -v error -y -ss "$2" -t "$3" -i "$1" \
    -filter_complex "$vf,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" \
    -loop 0 "$OUT/$4.gif"
  echo "$OUT/$4.gif ($(stat -c %s "$OUT/$4.gif") bytes)"
}

video() {
  ffmpeg -nostdin -v error -y -ss "$2" -t "$3" -i "$1" -vf "$FILL" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p \
    -c:a aac -b:a 192k -movflags +faststart "$OUT/$4.mp4"
  echo "$OUT/$4.mp4"
}

sheet() {
  local every=${2:-2} name
  name=$(basename "${1%.*}")
  ffmpeg -nostdin -v error -y -i "$1" -vf "fps=1/$every,scale=480:-2,drawtext=text='%{pts\:hms}':x=8:y=8:fontsize=28:fontcolor=white:box=1:boxcolor=black@0.6,tile=4x6" \
    -fps_mode vfr "$OUT/sheet-$name-%02d.jpg"
  ls "$OUT"/sheet-"$name"-*.jpg
}

# Cut list: tab-separated KIND SOURCE START ARG NAME; ARG is the duration (gif, video), the y-shift (header) or - (still).
# Relative sources resolve against the repo. Lines starting with # and empty lines are skipped.
batch() {
  local kind src start arg name n=0
  while IFS=$'\t' read -r kind src start arg name; do
    [ -z "$kind" ] || [ "${kind:0:1}" = "#" ] && continue
    [ "${src:0:1}" = "/" ] || src="$ROOT/$src"
    [ -f "$src" ] || { echo "nexus-media: $name: source not found: $src" >&2; exit 1; }
    case "$kind" in
      still) still "$src" "$start" "$name" ;;
      header) [ "$arg" = "-" ] && arg=0; header "$src" "$start" "$name" "$arg" ;;
      gif) gif "$src" "$start" "$arg" "$name" ;;
      video) video "$src" "$start" "$arg" "$name" ;;
      *) echo "nexus-media: $name: unknown kind $kind" >&2; exit 2 ;;
    esac
    n=$((n + 1))
  done < "$1"
  echo "batch: $n file(s) in $OUT"
}

cmd=${1:?usage: see the header of this script}
shift
case "$cmd" in
  still) still "$@" ;;
  header) header "$@" ;;
  gif) gif "$@" ;;
  video) video "$@" ;;
  sheet) sheet "$@" ;;
  batch) batch "$@" ;;
  *) echo "nexus-media: unknown command $cmd" >&2; exit 2 ;;
esac

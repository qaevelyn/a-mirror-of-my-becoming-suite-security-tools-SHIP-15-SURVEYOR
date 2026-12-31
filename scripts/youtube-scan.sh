#!/usr/bin/env bash
# youtube-scan v3 — captions with auto-caption fallback (English only)
# usage: bash youtube-scan.sh "YOUTUBE_URL_OR_ID"
set -u
FOOD="$HOME/Repos/Mirror-Project/mirror-food"
CAPDIR="$FOOD/youtube-captions"
IDX="$FOOD/youtube-transcripts.md"
mkdir -p "$CAPDIR"
URL="${1:-}"
if [ -z "$URL" ]; then echo "usage: bash youtube-scan.sh \"YOUTUBE_URL_OR_ID\""; exit 1; fi
case "$URL" in http*) ;; *) URL="https://www.youtube.com/watch?v=$URL" ;; esac
TMP="$(mktemp -d)" || exit 4
trap 'rm -rf "$TMP"' EXIT
echo "[yt3] $URL"
META="$(yt-dlp --skip-download --no-warnings --print "%(id)s" --print "%(title)s" "$URL" 2>/dev/null)"
VID="$(printf '%s\n' "$META" | sed -n 1p)"
TITLE="$(printf '%s\n' "$META" | sed -n 2p)"
if [ -z "$VID" ]; then echo "ABORT: could not resolve video id (check URL/network)"; exit 2; fi
echo "[yt3] video: ${TITLE:-$VID} ($VID)"
yt-dlp --skip-download --write-subs --write-auto-subs --sub-langs "en*,en-orig" --sub-format "srt/vtt/best" -o "$TMP/%(id)s.%(ext)s" "$URL" >/dev/null 2>&1
CAP="$(ls "$TMP/$VID.en.srt" "$TMP/$VID".*.srt "$TMP/$VID".*.vtt 2>/dev/null | head -1)"
KIND="human"
if [ -z "$CAP" ]; then
  echo "[yt3] no manual captions — falling back to auto captions…"
  yt-dlp --skip-download --write-auto-subs --sub-langs "en*,en-orig" --sub-format "vtt/best" -o "$TMP/%(id)s.%(ext)s" "$URL" >/dev/null 2>&1
  CAP="$(ls "$TMP/$VID".*.vtt "$TMP/$VID".*.srt 2>/dev/null | head -1)"
  KIND="auto"
fi
if [ -z "$CAP" ]; then echo "ABORT: no captions at all (human or auto) for $VID"; exit 3; fi
echo "[yt3] captions: $(basename "$CAP") ($KIND)"
EXT="${CAP##*.}"
DEST="$CAPDIR/$VID.$KIND.$EXT"
cp "$CAP" "$DEST"
CHARS="$(wc -c < "$DEST" | tr -d ' ')"
if [ ! -f "$IDX" ]; then printf "# YouTube transcripts index\n\n| date | video | kind | file | bytes |\n|---|---|---|---|---|\n" > "$IDX"; fi
printf "| %s | %s | %s | %s | %s |\n" "$(date +%F)" "${TITLE//|/-}" "$KIND" "$(basename "$DEST")" "$CHARS" >> "$IDX"
echo "[yt3] saved: $DEST"
echo "[yt3] index appended: $IDX"
echo "[yt3] done — $KIND captions, $CHARS bytes"

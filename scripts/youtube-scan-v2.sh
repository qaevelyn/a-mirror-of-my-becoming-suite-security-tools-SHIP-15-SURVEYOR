#!/bin/bash
# youtube-scan.sh v2 — 2026-11-04
# CHANGES from v1: output no longer goes to the Desktop. The cleaned transcript
# is APPENDED to a single running file in the same folder this script lives in
# (mirror-food/youtube-scan.txt) with a separator header per video.
# You override/curate that file on your end. stdout still prints the transcript
# so you can paste it to Z.
set -u
say() { echo "[$(date '+%H:%M:%S')] $*" >&2; }
say "preflight: locating yt-dlp ..."
YT_DLP=""
for c in yt-dlp "/opt/homebrew/bin/yt-dlp" "/usr/local/bin/yt-dlp" "$HOME/.local/bin/yt-dlp"; do
  command -v "$c" >/dev/null 2>&1 && YT_DLP="$c" && break
done
[ -z "$YT_DLP" ] && { say "ABORT: yt-dlp not found. Run: brew install yt-dlp"; exit 1; }
say "preflight hit: $YT_DLP"
INPUT="${1:-}"
[ -z "$INPUT" ] && { say "usage: bash youtube-scan.sh YOUTUBE_URL_OR_ID"; exit 1; }
VID=""
case "$INPUT" in
  *watch?v=*) VID="${INPUT##*watch?v=}"; VID="${VID%%&*}" ;;
  *youtu.be/*) VID="${INPUT##*youtu.be/}"; VID="${VID%%[?&]*}" ;;
  *) VID="$(printf '%s' "$INPUT" | grep -oE '[a-zA-Z0-9_-]{11}' | head -1)" ;;
esac
[ -z "$VID" ] && { say "ABORT: no video ID found"; exit 1; }
say "video ID = $VID"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
OUT="$HERE/youtube-scan.txt"
say "append target: $OUT"
TMP="$(mktemp -d /tmp/ytscan.XXXXXX)"
say "fetching transcript ..."
"$YT_DLP" --write-auto-sub --sub-lang en --skip-download --convert-subs srt -o "$TMP/%(id)s" "https://www.youtube.com/watch?v=$VID" >/dev/null 2>&1 || { say "ABORT: no captions available for this video"; exit 1; }
SRT="$TMP/${VID}.srt"
[ -f "$SRT" ] || { say "ABORT: caption file missing"; exit 1; }
sed '/^[0-9]*$/d; /^$/d; /-->/d' "$SRT" | awk '!seen[$0]++' | tr '\n' ' ' | sed 's/  */ /g;s/^ *//;s/ *$//' > "$TMP/clean.txt"
WORDS=$(wc -w < "$TMP/clean.txt" | tr -d ' ')
say "cleaned: $WORDS words"
if [ -f "$OUT" ] && grep -q "===== youtube-scan | $VID |" "$OUT"; then
  say "note: $VID already appears in $OUT — appending anyway (you override)."
fi
{
  echo ""
  echo "===== youtube-scan | $VID | $(date '+%Y-%m-%d %H:%M') | $WORDS words ====="
  cat "$TMP/clean.txt"
  echo ""
} >> "$OUT"
say "appended to: $OUT"
echo "------------------------------------------------------------------------"
cat "$TMP/clean.txt"
echo
echo "------------------------------------------------------------------------"

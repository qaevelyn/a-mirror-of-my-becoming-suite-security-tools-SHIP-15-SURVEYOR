#!/bin/bash
# P1 - Chain PRIV step: guard .gitignore, secure verified bak copy to private
# provenance store, remove bak from tree, commit removal (+ ride-along), push.
# NO history rewrite, NO force-push (P2/P3 ship next turn on receipts).
# Prints hashes only - never bak content.
HB(){ echo "[hb $(date +%H:%M:%S)] $*"; }
HB "P1 start - secure + remove + commit + push (history untouched)"
CANON=""
for c in "$HOME/Repos/qaevelyn.github.io" "$HOME/repos/qaevelyn.github.io" "$HOME/Documents/qaevelyn.github.io" "$HOME/Projects/qaevelyn.github.io" "$HOME/qaevelyn.github.io"; do
  [ -d "$c/.git" ] && CANON="$c" && break
done
[ -z "$CANON" ] && CANON=$(find "$HOME" -maxdepth 3 -type d -name qaevelyn.github.io -exec test -d '{}/.git' ';' -print 2>/dev/null | head -1)
[ -z "$CANON" ] && { HB "ABORT: no portfolio checkout found - nothing touched"; exit 1; }
BR=$(git -C "$CANON" rev-parse --abbrev-ref HEAD)
RU=$(git -C "$CANON" remote get-url origin 2>/dev/null)
HB "0 - $CANON | branch $BR | origin $RU"
[ "$BR" = "master" ] || { HB "ABORT: branch is $BR, expected master - nothing touched"; exit 1; }
case "$RU" in *qaevelyn/qaevelyn.github.io*) ;; *) HB "ABORT: unexpected origin - nothing touched"; exit 1;; esac
BAK="white-papers/tourist-to-student.md.bak-privacy"
SRC="$CANON/$BAK"
if ! git -C "$CANON" ls-files --error-unmatch "$BAK" >/dev/null 2>&1; then
  HB "EXIT: bak not tracked at HEAD - P1 already done or never needed - nothing to do"; exit 0
fi
[ -f "$SRC" ] || { HB "ABORT: tracked but missing from worktree - stop, paste this back"; exit 1; }
GB=$(git -C "$CANON" rev-parse "HEAD:$BAK")
HB "0 - HEAD blob $GB (hash only, content never read)"
STORE=""
for d in "$HOME/Repos/"*provenance* "$HOME/repos/"*provenance*; do [ -d "$d" ] && STORE="$d" && break; done
if [ -z "$STORE" ]; then
  if [ -d "$HOME/Repos" ]; then STORE="$HOME/Repos/mirror-provenance"; else STORE="$HOME/mirror-provenance"; fi
  mkdir -p "$STORE" && HB "1 - private store created: $STORE"
else
  HB "1 - private store found: $STORE"
fi
chmod 700 "$STORE"
DST="$STORE/tourist-to-student.md.bak-privacy.$(date +%Y%m%d)"
cp -p "$SRC" "$DST" && chmod 600 "$DST" || { HB "ABORT: copy failed - nothing touched"; exit 1; }
S1=$(shasum -a 256 "$SRC" | cut -d' ' -f1)
S2=$(shasum -a 256 "$DST" | cut -d' ' -f1)
GC=$(git -C "$CANON" hash-object "$DST")
HB "2 - sha256 src  $S1"
HB "2 - sha256 copy $S2"
HB "2 - blob(copy) $GC vs blob(HEAD) $GB"
if [ "$S1" != "$S2" ] || [ "$GC" != "$GB" ]; then
  HB "ABORT: verify mismatch - copy kept at $DST - NOTHING removed - paste this back"; exit 1
fi
HB "2 - VERIFIED: copy byte-identical to HEAD blob (old goes when new is proven)"
GI="$CANON/.gitignore"
if git -C "$CANON" check-ignore -q "x.bak-privacy" 2>/dev/null; then
  HB "3 - .gitignore already guards *.bak-privacy"; PS="$BAK"
else
  printf '\n# privacy: never track pre-redaction backups (Chain PRIV, Evelyn ruling 2026-10-03)\n*.bak-privacy\n' >> "$GI"
  git -C "$CANON" add .gitignore
  PS="$BAK .gitignore"
  HB "3 - .gitignore guard added FIRST so no auto-run can re-add the bak"
fi
git -C "$CANON" rm --cached -q "$BAK" || { HB "ABORT: rm --cached failed - copy safe at $DST"; exit 1; }
rm -f "$SRC"
git -C "$CANON" commit -q -m "privacy: pre-redaction backup removed from tree - verified copy secured in private provenance store (sha256 ${S2:0:12}); blob ${GB:0:10} remains in history; rewrite + cache purge follow (Chain PRIV); removal note to be recorded in white-papers record changelog" -- $PS \
  && HB "3 - privacy commit $(git -C "$CANON" rev-parse --short HEAD)"
if git -C "$CANON" status --porcelain | grep -q "tracking/social-posts.json"; then
  echo "  ride-along numstat:"
  git -C "$CANON" diff --cached --numstat -- tracking/social-posts.json | sed 's/^/  /'
  git -C "$CANON" add tracking/social-posts.json 2>/dev/null
  git -C "$CANON" commit -q -m "tracking: social posts ride-along 2026-10-17 (Evelyn do-this-now 17:04)" -- tracking/social-posts.json \
    && HB "4 - ride-along commit $(git -C "$CANON" rev-parse --short HEAD)"
else
  HB "4 - social-posts.json already committed - skipped"
fi
PO=$(git -C "$CANON" push origin master 2>&1); RC=$?
echo "$PO" | sed 's/^/  /'
if [ "$RC" -eq 0 ]; then HB "5 - pushed; HEAD now $(git -C "$CANON" rev-parse --short HEAD)"; else HB "5 - PUSH FAILED rc=$RC - commits are local; push manually and paste output"; fi
git -C "$CANON" log --oneline -3 | sed 's/^/  /'
git -C "$CANON" status -sb | head -3 | sed 's/^/  /'
HB "P1 done - tree clean at HEAD; secured copy: $DST"
echo "NOTE: secured file IS the pre-redaction record - content never printed, never paste it anywhere."
echo "VERIFY: P1 wrote ONLY: $STORE + qaevelyn.github.io commit/push - paste the whole output back"

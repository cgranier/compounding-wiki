#!/usr/bin/env bash
# EOF-corruption tripwire for the wiki.
# Blocks commits of staged .md files that (a) contain NUL bytes — the signature of a
# shrinking-write / padding corruption bug, (b) lack a trailing newline, or (c) end
# mid-wikilink. These are the cheap, deterministic signatures of a file that got
# silently truncated or corrupted on its way to disk (e.g. through a bad copy or a
# network/FUSE-backed mount).
#
# Install: copy to .git/hooks/pre-commit (Git for Windows runs hooks with bundled bash):
#   Copy-Item scripts/pre-commit-tripwire.sh .git/hooks/pre-commit
fail=0
while IFS= read -r f; do
  [ -f "$f" ] || continue
  if grep -qP '\x00' "$f" 2>/dev/null; then
    echo "NULL BYTES (padding bug): $f"
    fail=1
    continue
  fi
  # Trailing-newline check skips raw/ — some web-clipped captures legitimately end
  # without one. Null-byte + wikilink checks still apply there.
  case "$f" in raw/*) ;; *)
    last_char=$(tail -c 1 "$f" | od -An -c | tr -d ' \n')
    if [ "$last_char" != "\n" ]; then
      echo "TRUNCATION? no trailing newline: $f"
      fail=1
    fi
  ;; esac
  last_line=$(tail -c 200 "$f" | tail -n 1)
  case "$last_line" in
    *"[["*) echo "$last_line" | grep -q "]]" || { echo "TRUNCATION? unclosed wikilink at EOF: $f"; fail=1; } ;;
  esac
done < <(git diff --cached --name-only --diff-filter=ACM -- '*.md')
[ $fail -eq 0 ] || { echo "Commit blocked — verify the flagged tails (EOF-corruption tripwire)."; exit 1; }

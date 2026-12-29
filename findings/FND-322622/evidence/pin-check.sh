#!/bin/sh
# Every file of the pinned commit, by blob hash, checked in the container.
cd /work/pin || exit 1
echo "this check ran at $(date -u +%H:%M:%SZ)"
ok=0; bad=0; n=0
while read -r sha path; do
  [ -n "$path" ] || continue
  n=$((n + 1))
  got=$(git hash-object "$path" 2>/dev/null)
  if [ "$got" = "$sha" ]; then ok=$((ok + 1)); else bad=$((bad + 1)); echo "  MISMATCH $path: pinned $sha got $got"; fi
done < /work/repro/expected-blobs.txt
echo "files the pinned commit lists: $n"
echo "files whose blob hash equals the pinned one: $ok"
echo "files that differ or are missing: $bad"
echo
echo "the files this lead is about, by blob:"
for f in src/descriptor/mr.rs src/descriptor/mux.rs src/psbt/mod.rs src/psbt/finalizer.rs; do
  printf "  %-28s %s\n" "$f" "$(git hash-object $f)"
done
echo
echo "anything here the pinned commit does not list:"
find . -type f ! -path "./.git/*" | sed 's|^\./||' | sort > /tmp/have.txt
cut -d' ' -f2- /work/repro/expected-blobs.txt | sort > /tmp/want.txt
comm -23 /tmp/have.txt /tmp/want.txt | sed 's/^/  /'
echo "     (nothing above means the tree is exactly the pinned one)"

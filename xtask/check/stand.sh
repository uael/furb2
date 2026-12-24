#!/bin/sh
# Makes target/ready in a copy of this repository that has none, as on another machine: the furb of main with its texts, as a landing puts it there. It says nothing, and takes no time once that stands.
# One build in the cache of that machine serves all copies: each one made its own, and four of them took 234 s for what one makes in 50.
set -e
m=$(git rev-parse --short=9 main 2>/dev/null || git rev-parse --short=9 origin/main)
[ "$(readlink target/ready)" = "builds/$m" ] && [ -x target/ready/furb ] && exit 0
s=${XDG_CACHE_HOME:-$HOME/.cache}/furb-stand; b=$s/builds/$m; t=$s/tree; n=$s/new; mkdir -p "$s/builds" "$t" target/builds
exec 9> "$s/lock"; flock 9
if [ ! -d "$b" ]; then
  rm -rf "$n"; mkdir -p "$n"; git archive "$m" | tar -x -C "$n"
  rsync -rlpc --delete --exclude /target "$n/" "$t/"; rm -rf "$n"
  (cd "$t" && CARGO_TARGET_DIR=$t/target cargo build -q -p furb 9>&-)
  mkdir -p "$n/crates/furb-agent" "$n/crates/furb-window"
  cp "$t/target/debug/furb" "$n/furb"; cp -R "$t/kits" "$n/kits"; cp -R "$t/crates/furb-agent/text" "$t/crates/furb-agent/interpreter" "$n/crates/furb-agent/"; cp -R "$t/crates/furb-window/widgets" "$n/crates/furb-window/"
  mv "$n" "$b"; ls -dt "$s"/builds/* | tail -n +5 | xargs -r rm -rf
fi
rm -rf "target/builds/$m"; cp -R --reflink=auto "$b" "target/builds/$m"
[ -L target/ready ] || rm -rf target/ready
ln -s "builds/$m" target/ready.new && mv -T target/ready.new target/ready

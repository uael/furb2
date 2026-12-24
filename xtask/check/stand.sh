#!/bin/sh
# Makes target/ready in a copy of this repository that has none, as on another machine: the furb of main with its texts, as a landing puts it there. It says nothing, and takes no time once that stands.
# One build in the cache of that machine serves all copies: each one made its own, and four of them took 234 s for what one makes in 50.
# `stand.sh own` is for a copy with a draft: when its Rust is not that of main, target/ready holds a furb of it, so no check there plays another program than the draft.
set -e
m=$(git rev-parse --short=9 main 2>/dev/null || git rev-parse --short=9 origin/main); as=$m
[ "$1" = own ] && ! git diff --quiet "$m" -- crates Cargo.toml Cargo.lock ':!*.md' ':!*.py' && as=own
[ "$(readlink target/ready)" = "builds/$m" ] && [ -x target/ready/furb ] && [ -e target/debug/furb ] && [ $as = "$m" ] && exit 0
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
rm -rf "target/builds/$as"; cp -R --reflink=auto "$b" "target/builds/$as"
if [ $as = own ]; then
  # Its build begins with what the crates of others gave there. Never both in one target: cargo takes a crate of one copy for that of the other, by its time, and one draft was built with the crate of another main. So each file of ours is new here.
  if [ ! -d target/debug/build ]; then mkdir -p target; rm -rf target/debug; cp -R --reflink=auto "$t/target/debug" target/debug; find crates xtask Cargo.toml \( -name '*.rs' -o -name Cargo.toml \) -exec touch {} +; fi
  exec 9>&-; cargo build -q -p furb; rm target/builds/own/furb; cp target/debug/furb target/builds/own/furb
fi
[ -e target/debug/furb ] || { mkdir -p target/debug; cp "$b/furb" target/debug/furb; }  # where a check of the window looks
[ -L target/ready ] || rm -rf target/ready
ln -s "builds/$as" target/ready.new && mv -T target/ready.new target/ready

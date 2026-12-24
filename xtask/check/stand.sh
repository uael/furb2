#!/bin/sh
# Makes target/ready in a copy of this repository that has none, as on another machine: the furb of main with its texts, as a landing puts it there. It says nothing, and takes no time once that stands.
set -e
m=$(git rev-parse --short=9 main 2>/dev/null || git rev-parse --short=9 origin/main)
[ "$(readlink target/ready)" = "builds/$m" ] && [ -x target/ready/furb ] && exit 0
t=target/main-tree; n=target/main-new; mkdir -p $t; rm -rf $n; mkdir -p $n; git archive "$m" | tar -x -C $n
rsync -rlpc --delete --exclude /target $n/ $t/; rm -rf $n
(cd $t && CARGO_TARGET_DIR=$PWD/target cargo build -q -p furb)
b=target/builds/$m; rm -rf $b; mkdir -p $b/crates/furb-agent $b/crates/furb-window
cp $t/target/debug/furb $b/furb; cp -R $t/kits $b/kits; cp -R $t/crates/furb-agent/text $t/crates/furb-agent/interpreter $b/crates/furb-agent/; cp -R $t/crates/furb-window/widgets $b/crates/furb-window/
[ -L target/ready ] || rm -rf target/ready
ln -s builds/$m target/ready.new && mv -T target/ready.new target/ready

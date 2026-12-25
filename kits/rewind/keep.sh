# Keeps the files of a folder as they are now in a store of its own beside that of git, which it changes in nothing, and puts them back.
# agent.py runs it as `bash -o pipefail keep.sh STEP WEEK [WORD..]`: a file and no text of a command, since the log of each agent and each window that opens held these 9 kB once for each look.
set -e
step=$1 week=$2; shift 2
# What furb writes beside a file for a moment, as crates/furb-machine names it
ours=(':(exclude,glob)**/.*[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f].part' ':(exclude,glob)**/.*[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f].new' ':(exclude,glob)**/.*.[0-9]*-[0-9]*.part')

find_top() {
command -v git >/dev/null || { echo "git is not installed here"; exit 1; }
# On a Mac without its tools for developers /usr/bin/git does nothing but open a dialog that offers them
if [ -d /System/Library ] && [ ! -e /Library/Developer/CommandLineTools/usr/bin/git ] && [ ! -e /var/db/xcode_select_link ] && [ "$(command -v git)" = /usr/bin/git ]; then
xcode-select -p >/dev/null 2>&1 || { echo "git is not installed here"; exit 1; }; fi
cd -P .; here=$PWD; top= own= all= head= shelf=
on_shelf() { shelf="$(printf %s "$here" | cksum)"; shelf="$(cd "$TMPDIR/../.."; pwd)/.furb/rewind/${shelf// /-}"; }
{ IFS= read -r top && IFS= read -r own && IFS= read -r all && IFS= read -r head; } < <(git rev-parse --show-toplevel --absolute-git-dir --git-common-dir HEAD 2>/dev/null) || true
case $all in /*) ;; *) all="$here/$all";; esac
[ "$head" != HEAD ] || head=
# A folder in which no git tracks anything has a repository of its own on the shelf of this session, and none in itself
[ -n "$top" ] && { [ "$here" = "$top" ] || [ -n "$(git ls-files -- . | head -1)" ]; } || { on_shelf; top="$here"; own="$shelf"; all="$shelf"; head=; export GIT_DIR="$shelf" GIT_WORK_TREE="$here"; }
cd "$top"
}

fits() {
if [ -n "$shelf" ]; then
case "$(cd; pwd -P)/" in "${here%/}"/*) echo "no git repository holds them, and all that stands in a home is too much to keep"; exit 1;; esac
each() { find . \( -name node_modules -o -name .venv -o -name __pycache__ -o -name .DS_Store \) -prune -o "$@" 2>/dev/null || true; }
# One list of names and sizes, since a session of a test begins here each time. A name of a group can hold a space, so the size is the first number after it
each -ls | awk '{ for (i = 7; i < NF && $i !~ /^[0-9]+$/;) i++ } NR > 2000 { much = 1; exit } $3 ~ /^-/ && $i <= 20480000 { sum += $i } END { exit much || !NR || sum > 51200000 }' ||
  { echo "no git repository holds them, and without one furb keeps no more than 2,000 files and 50 MB"; exit 1; }
# From inside the folder of the session: by its whole path this would make that folder anew, once a person moved or deleted the session meanwhile
[ -e "$shelf/made" ] || { (cd "$TMPDIR/../.." && mkdir -p ".furb/rewind/${shelf##*/}/info"); printf '%s\n' node_modules/ .venv/ __pycache__/ .DS_Store > "$shelf/info/exclude"; n=0
# Two first looks at once meet at the lock of its settings, where git ends with 128 for one of them: that one waits and tries again
until git init -q --template= >/dev/null 2>&1 || [ $n = 50 ] || [ ! -d "$shelf" ]; do n=$((n + 1)); sleep 0.1; done; touch "$shelf/made"; }
fi
}

store() {
export GIT_OBJECT_DIRECTORY="$all/furb/$week" GIT_ALTERNATE_OBJECT_DIRECTORIES="$all/objects" GIT_INDEX_FILE="$own/furb.index.$$"
[ -d "$GIT_OBJECT_DIRECTORY" ] || { mkdir "$all/furb" 2>/dev/null || true; mkdir "$GIT_OBJECT_DIRECTORY" 2>/dev/null || [ -d "$GIT_OBJECT_DIRECTORY" ] || { echo "the folder in which furb keeps files is gone"; exit 1; }; }
}

every_store() {
find_top; store
[ -n "$shelf" ] || on_shelf
# what stood on the shelf before somebody began a repository here is found too
for week in "$all"/furb/2* "$shelf"/furb/2*; do [ ! -d "$week" ] || GIT_ALTERNATE_OBJECT_DIRECTORIES="$GIT_ALTERNATE_OBJECT_DIRECTORIES:$week"; done
}

# keep [TREE]: what changed by commands since that tree, then what was too large, the tree, the commit, and the top.
keep() {
find_top; fits; store
began="$GIT_OBJECT_DIRECTORY/began"; last= found=1 whole=1 big= new=()
# Most looks find what the last one kept, of whichever agent: then one step of git on its index says so, and nothing is written.
[ ! -e "$own/furb.look" ] || IFS= read -r last < "$own/furb.look" || true
tree=${last#* }; held="$own/furb.index.at-$tree"
if [ "${last%% *}" = "$week" ] && [ "$held" -nt "$began" ]; then
found= whole= how=-dmo
else held="$own/index"; whole= how=-o; fi
while IFS= read -r -d '' one; do found=1; case $one in "? "*/) whole=1;; "? "*) new+=("./${one#??}");; esac; done < <(GIT_INDEX_FILE="$held" git ls-files -zt $how --exclude-standard -- . "${ours[@]}" || printf '? /\0')
# What is large, nested or much is weighed file by file below, by thirty programs. All else is in one step of git: fifteen agents in one folder made a fifth of all processes of a machine
[ ${#new[@]} = 0 ] || [ -n "$whole" ] || { [ ${#new[@]} -le 200 ] && [ -z "$(find "${new[@]}" -size +39000 -print -quit 2>/dev/null)" ]; } || whole=1
if [ -n "$found" ]; then
trap 'rm -f "$GIT_INDEX_FILE" "$GIT_INDEX_FILE".*' EXIT
# Each week has a store that needs no other one, so the oldest goes whole. The four last that had work stay.
[ -e "$began" ] || { touch "$began"; ls -dr "$all"/furb/2* | tail -n +5 | tr '\n' '\0' | xargs -0 rm -rf --; find "$own" -maxdepth 1 -name 'furb.index*' -ctime +1 -delete 2>/dev/null || true; }  # another look can take one away while find reads the folder, which it calls a failure
# -p, since git reads a file again only when it is no older than the index
cp -p "$held" "$GIT_INDEX_FILE" 2>/dev/null || { [ $how = -o ] && [ ! -e "$held" ] && how=-A; } || whole=1  # a repository with no index yet begins with none. Else another look can have taken it away, and an empty index with -u would be an empty tree
# git add passes over a file that it cannot read and ends with 1. Past 127 it ended early, and the tree would be an older one that is told as that of now
ended() { echo "git could not read them: $(printf '%s\n' "$said" | grep '^fatal' | tail -n 1)"; exit 1; }
if [ -n "$whole" ]; then
git ls-files -oz --exclude-standard -- . "${ours[@]}" > "$GIT_INDEX_FILE.new"
many=$(tr -dc '\0' < "$GIT_INDEX_FILE.new" | wc -c | tr -d ' ')
[ "$many" -le 20000 ] || { echo "$many files there are new to it. Name those that need no keeping in .gitignore"; exit 1; }
# A name that ends with / is a repository of its own, whose files git leaves to it. du would walk each one whole.
# The shell of furb fails with any part of a pipe: grep does when nothing is new, and du when a file goes meanwhile.
nested=$(tr '\0' '\n' < "$GIT_INDEX_FILE.new" | sed -n 's|/$||p')
{ printf '%s\n' . "${ours[@]}"; grep -zv '/$' "$GIT_INDEX_FILE.new" | xargs -0 -r du -k -- 2>/dev/null | awk -F '\t' '$1 > 20000 { print ":(exclude,top,literal)" $2 }' || true; } > "$GIT_INDEX_FILE.paths"
said=$({ cat "$GIT_INDEX_FILE.paths"; [ -z "$nested" ] || printf '%s\n' "$nested" | sed 's/^/:(exclude,top,literal)/'; } | git add -A --ignore-errors --pathspec-from-file=- 2>&1 >/dev/null) || [ $? -lt 128 ] || ended
big=$(sed -n 's/^:(exclude,top,literal)//p' "$GIT_INDEX_FILE.paths" | tr '\n' '\0' | xargs -0 -r sh -c 'stat -c "%Y %s %n" -- "$@" 2>/dev/null || stat -f "%m %z %N" -- "$@"' sh | tr '\n' '\t' || true)
[ -z "$nested" ] || big="0 $(printf '%s\n' "$nested" | wc -l | tr -d ' ') /	$big"
else [ ${#new[@]} = 0 ] && [ $how != -A ] && all_=-u || all_=-A; said=$(git add $all_ --ignore-errors -- . "${ours[@]}" 2>&1 >/dev/null) || [ $? -lt 128 ] || ended; fi
tree=$(git write-tree)
kept="$own/furb.index.at-$tree"
mv "$GIT_INDEX_FILE" "$kept"; [ -n "$whole" ] || trap - EXIT
printf '%s %s\n' "$week" "$tree" > "$own/furb.look"  # one that is read half written names no index, and that look reads all
# Two looks at once leave an index that nothing names. It is older than the one from which this look began.
for one in "$own"/furb.index.at-*; do if [ "$one" != "$kept" ] && { [ "$one" = "$held" ] || [ "$one" -ot "$held" ]; }; then rm -f "$one"; fi; done
fi
# What commands changed since the tree $1, for the window: more than 200 files are of another branch, or made by a tool.
rows= n=0
[ "${1:-$tree}" = "$tree" ] || while [ $((n += 1)) -le 201 ] && IFS= read -r one; do rows="$rows
$one"; done < <(git -c core.quotepath=off diff-tree -r --numstat --no-renames "$1" "$tree" -- . ':(exclude,glob)**/.furb/**' 2>/dev/null)
[ -z "$rows" ] || printf 'changed by commands%s\n' "$rows"
printf '\n%s\n%s\n%s\n%s\n' "$big" "$tree" "$head" "$PWD"
}

# differs OLD NEW ..: the state and the name of each path that differs, of each pair of trees.
differs() {
every_store
while [ $# -gt 1 ]; do
git cat-file -e "$1" 2>/dev/null && git cat-file -e "$2" 2>/dev/null || { echo "furb keeps files for four weeks of work, and that is longer ago"; exit 1; }
git diff-tree -r -z --no-renames --name-status "$1" "$2"; shift 2; done
}

# put TREE: writes the paths of stdin as they stand in that tree.
put() {
every_store
trap 'rm -f "$GIT_INDEX_FILE"' EXIT
git read-tree "$1"
git checkout-index -f -z --stdin
}

# drop TOP: takes the paths of stdin away, and each folder that is empty then.
drop() {
here=$(pwd); cd "$1"
xargs -0 sh -c 'for path; do rm -f -- "$path"; rmdir -p -- "$(dirname -- "$path")" 2>/dev/null; done; true' sh
mkdir -p -- "$here"
}

# times TOP: when each path of stdin last changed, with the fraction of its second, by which what a person writes right after a command is told from what that one wrote. 0 for one that is gone.
times() {
cd "$1"; export LC_ALL=C  # else the fraction can come behind a comma
case $(stat -c %.9Z . 2>/dev/null) in [0-9]*.*) how="-c %.9Z";; *) if stat -c %Z . >/dev/null 2>&1; then how="-c %Z"; else how="-f %Fc"; fi;; esac
how=$how xargs -0 sh -c 'said=$(stat $how -- "$@" 2>/dev/null) && printf "%s\n" "$said" || for path; do stat $how -- "$path" 2>/dev/null || echo 0; done' sh
}

# gone: takes the one path of stdin away.
gone() {
IFS= read -r path || [ -n "$path" ]
case $path in "~/"*) path="$HOME/${path#??}";; esac
rm -f -- "$path"
}

"$step" "$@"

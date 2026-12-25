#!/bin/sh
# Installs furb for the person who runs it, brings a newer one, and takes it away again:
#
#   curl -fsSL @FROM@/install.sh | sh
#   curl -fsSL @FROM@/install.sh | sh -s -- --remove
#
# xtask/dist.py writes the release and the sha256 of each of its archives into it, so the script and what it takes are always of one release.
# Each furb stands whole in a folder of its own, and one link names the newest. So a session that is open keeps the texts that it reads until it has gone over.
set -eu
FROM='@FROM@' NEW='@NAME@' SUMS='@SUMS@' PYTHON='@PYTHON@' PYTHONS='@PYTHONS@'
MARK='# from the installer of furb'

fail() { printf 'furb: %s\n' "$*" >&2; exit 1; }
near() { case $1 in "$HOME"/*) printf '~%s' "${1#"$HOME"}" ;; *) printf %s "$1" ;; esac; }
sum() { if command -v sha256sum >/dev/null; then sha256sum < "$1"; else shasum -a 256 < "$1"; fi | cut -c 1-64; }
take() {
  if command -v curl >/dev/null; then curl -fsSL --retry 3 -o "$2" "$1"
  elif command -v wget >/dev/null; then wget -q -O "$2" "$1"
  else fail "this machine has neither curl nor wget, and one of them has to bring the archive"; fi
}

system() {
  on=$(uname -sm)
  [ "$on" != "Darwin x86_64" ] || [ "$(sysctl -n sysctl.proc_translated 2>/dev/null)" != 1 ] || on="Darwin arm64"  # a shell that runs translated on Apple silicon
  case $on in MINGW* | MSYS* | CYGWIN*) fail "furb does not run on Windows itself. It runs in WSL, the Linux that comes with Windows. Type  wsl --install  in PowerShell, open the Ubuntu that this brings, and run the same line there" ;; esac
  case $on in
    "Darwin arm64") target=aarch64-apple-darwin ;;
    "Linux aarch64" | "Linux arm64") target=aarch64-unknown-linux-musl ;;
    "Linux x86_64" | "Linux amd64") target=x86_64-unknown-linux-musl ;;
    *) target=none ;;
  esac
  wanted=$(printf '%s\n' "$SUMS" | sed -n "s/^\([0-9a-f]*\) $target\$/\1/p")
  [ -n "$wanted" ] || fail "there is no furb for this machine, which is $on. It runs on: $(printf '%s\n' "$SUMS" | sed -e 's/^[0-9a-f]* //' -e 's/aarch64-apple-darwin/a Mac with Apple silicon/' -e 's/aarch64-unknown-linux-musl/Linux on arm64/' -e 's/x86_64-unknown-linux-musl/Linux on x86_64/' | paste -sd , - | sed 's/,/, /g')"
}

# Each kit of furb runs its programs by python3. That of a Mac without the developer tools is a stub, which opens a dialog, and that of a small Linux can lack a part.
FITS='import sqlite3, ssl, sys; sys.exit(sys.version_info < (3, 9))'
python_at() { at=$(command -v python3) && { [ "$at" != /usr/bin/python3 ] || [ "$(uname)" != Darwin ] || xcode-select -p >/dev/null 2>&1; } && echo "$at"; }
python_fits() { at=$(python_at) && "$at" -c "$FITS" </dev/null 2>/dev/null; }

# Brings a Python for furb alone. It stands beside each furb and is linked from those that take it, so an update brings none that stands here.
bring_python() {
  kind=$target; ls /lib/ld-musl-* >/dev/null 2>&1 || kind=$(echo "$target" | sed 's/musl$/gnu/')
  must=$(printf '%s\n' "$PYTHONS" | sed -n "s/^\([0-9a-f]*\) $kind\$/\1/p"); at=$DATA/python-$(echo "$must" | cut -c 1-12)
  [ -d "$at" ] || {
    echo "This machine has no python3 of 3.9 or newer, which furb needs, so one comes for furb alone"
    (take "$PYTHON-$kind-install_only_stripped.tar.gz" "$new/python.tar.gz") && [ "$(sum "$new/python.tar.gz")" = "$must" ] && tar -xzf "$new/python.tar.gz" -C "$new" &&
      "$new/python/bin/python3" -c "$FITS" </dev/null && mv "$new/python" "$at"
  } || { [ -n "$before" ] && at=$(readlink "$before/python"); } && ln -s "$at" "$own"  # that of the furb before still serves
}

# What he can do when that did not come.
needs_python() {
  sudo="sudo "; [ "$(id -u)" != 0 ] || sudo=
  if python_at >/dev/null; then by=  # his system brings only an older one
  elif [ "$(uname)" = Darwin ]; then by="xcode-select --install"
  elif command -v apt-get >/dev/null; then by="${sudo}apt install python3"
  elif command -v dnf >/dev/null; then by="${sudo}dnf install python3"
  elif command -v apk >/dev/null; then by="${sudo}apk add python3"
  elif command -v zypper >/dev/null; then by="${sudo}zypper install python3"
  elif command -v pacman >/dev/null; then by="${sudo}pacman -S python"
  else by=; fi
  echo "No model can answer yet: furb needs python3 of 3.9 or newer, this machine has none, and the one for furb did not come."
  echo "Run the same line again${by:+, or bring one by  $by}"
}

# The folders of furb that stand here, one in a line. Only what holds its engine is one.
stand() { for one in "$DATA"/*/crates/furb-agent/text/engine.py; do [ ! -f "$one" ] || printf '%s\n' "${one%/crates/furb-agent/text/engine.py}"; done; }

# What a session reads: the folder of its texts, and the one with which it begins again. And what a command starts, by the link of a package or by that of this script.
needed() { readlink "$DATA/.bin/furb" "$HOME/.local/bin/furb" 2>/dev/null || :; for one in "$KEPT"/sessions/*; do [ ! -L "$one/.build" ] || readlink "$one/.build"; [ ! -f "$one/build.json" ] || { cat "$one/build.json"; echo; }; done; }

# Takes away each older furb that no session reads and that nothing runs, such as a window that a menu holds back. The one of a moment ago stays.
sweep() {
  used=$(needed; if [ -d /proc/self ]; then ls -l /proc/[0-9]*/exe; else lsof -Fn "$DATA"/*/furb; fi 2>/dev/null || :)
  stand | while read -r one; do
    case "$one" in "$DATA/$NEW" | "$1") continue ;; esac
    case "$used" in *"$one"*) ;; *) rm -rf "$one" ;; esac
  done
  for one in "$DATA"/python-*; do case "$(for furb in "$DATA"/*/python; do readlink "$furb" || :; done)" in *"$one"*) continue ;; esac; rm -rf "$one"; done
}

# The file in which his shell learns its PATH.
shell_file() {
  case ${SHELL:-} in
    */zsh) echo "${ZDOTDIR:-$HOME}/.zshrc" ;;
    */bash)
      [ "$(uname)" = Darwin ] || { echo "$HOME/.bashrc"; return; }
      for one in .bash_profile .bash_login .profile; do [ ! -r "$HOME/$one" ] || { echo "$HOME/$one"; return; }; done  # a login reads the first of these alone, so a new one would shut out what he has
      echo "$HOME/.bash_profile" ;;
    */fish) echo "${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d/furb.fish" ;;
    *) echo "$HOME/.profile" ;;
  esac
}

# The newest things of this furb that the one before did not have.
news() {
  awk -v old="$1" '
    $1 == old { found = 1; exit }
    { $1 = ""; sub(/^ /, "") }
    /^(fix|revert)[!:(]/ { mends++; next }
    /^(refactor|test|docs|chore|perf|build|ci|style)[!:(]/ { next }
    { sub(/^feat[^:]*: */, ""); if (++many <= 8) line[many] = $0 }
    END {
      if (!found || !many && !mends) exit
      print "New since the one before:"
      for (n = 1; n <= many && n <= 8; n++) print "  - " line[n]
      if (many > 8) printf "  and %d more\n", many - 8
      if (mends) printf "  and %d repair%s\n", mends, (mends > 1 ? "s" : "")
    }' "$DATA/$NEW/changes"
}

install() {
  system
  [ ! -e "$LINK" ] && [ ! -L "$LINK" ] || case "$(readlink "$LINK" || :)" in "$DATA"/*) ;; *) fail "$(near "$LINK") is there already and does not come from here. Move it away, and run the same line again" ;; esac
  before=$(readlink "$LINK" 2>/dev/null || :); before=${before%/furb}
  mkdir -p "$DATA" "$BIN"
  new=$(mktemp -d "$DATA/.new.XXXXXX"); trap 'rm -rf "$new"' EXIT; trap 'exit 1' HUP INT TERM
  if [ ! -d "$DATA/$NEW" ]; then
    echo "furb ${NEW%-*} comes from $FROM"
    take "$FROM/furb-$target.tar.gz" "$new/furb.tar.gz" || fail "$FROM/furb-$target.tar.gz did not come. Nothing changed here. Run the same line again"
    [ "$(sum "$new/furb.tar.gz")" = "$wanted" ] || fail "the archive that came is not the one of this release, so it was thrown away and nothing changed here. Run the same line again"
    mkdir "$new/furb"; tar -xzf "$new/furb.tar.gz" -C "$new/furb"
    mkdir "$new/furb/snapshots"  # what it makes once for all sessions, so that goes with it
    "$new/furb/furb" --help >/dev/null || fail "the furb of this release does not run on this machine, so nothing changed here"
    mv "$new/furb" "$DATA/$NEW"
  fi
  own=$DATA/$NEW/python lacks=
  if python_fits; then rm -f "$own/first"  # one that he installed since
  elif [ -d "$own" ] || bring_python; then
    # What runs for a session finds its own one behind all others, so one that he installs later serves at once. `first` goes before an older one.
    if command -v python3 >/dev/null; then ln -sfn bin "$own/first"; else rm -f "$own/first"; fi
  else lacks=1; fi
  ln -s "$DATA/$NEW/furb" "$BIN/.furb.$$"; mv -f "$BIN/.furb.$$" "$LINK"  # in one step, so each moment has a furb
  sweep "$before"

  if [ "$before" = "$DATA/$NEW" ]; then echo "furb ${NEW%-*} stands here already, and it is the newest"
  elif [ -n "$before" ]; then echo "furb ${NEW%-*} is here. What is open takes it by itself"; news "${before##*-}" || :
  else echo "furb ${NEW%-*} is here, in $(near "$DATA")"; fi
  [ "$BIN" = "$DATA/.bin" ] || case ":$PATH:" in  # a package of pip, npm or cargo has a command of its own
    *":$BIN:"*)
      other=$(command -v furb || :)
      [ "$other" = "$LINK" ] || echo "Another furb comes first in your PATH: $other. This one is $(near "$LINK")"
      echo "Next: go to a folder of yours and type  furb" ;;
    *)
      file=$(shell_file)
      if ! grep -qsF "$MARK" "$file"; then
        mkdir -p "$(dirname "$file")"
        case $file in *.fish) line='fish_add_path "$HOME/.local/bin"' ;; *) line='export PATH="$HOME/.local/bin:$PATH"' ;; esac
        [ -z "$(tail -c 1 "$file" 2>/dev/null)" ] || echo >> "$file"  # its last line can lack an end
        printf '%s  %s\n' "$line" "$MARK" >> "$file"
        echo "$(near "$file") puts it into the PATH of each new terminal"
      fi
      echo "Next: open a new terminal, go to a folder of yours and type  furb"
      echo "In this terminal its name is  $(near "$LINK")" ;;
  esac
  [ -z "$lacks" ] || needs_python
}

# What runs with this furb, one in a line: its number and its words. A window bears the short name by which he called it, so its program tells it.
running() {
  if [ -d /proc/self ]; then
    for one in /proc/[0-9]*; do
      words=$({ tr '\0' ' ' < "$one/cmdline"; } 2>/dev/null) || continue
      case "$(readlink "$one/exe" 2>/dev/null) $words" in "$DATA"/python-*) ;; "$DATA"/*) printf '%s %s\n' "${one#/proc/}" "$words" ;; esac
    done
  else
    own=" $(lsof -t "$DATA"/*/furb 2>/dev/null | tr '\n' ' ')"  # both by the environment, or awk would find its own words
    ps -axo pid=,command= | OWN=$own LINK=$LINK awk '{ pid = $1; sub(/^ *[0-9]+ /, "") } index(ENVIRON["OWN"], " " pid " ") || index($0, ENVIRON["LINK"] " serve ") == 1 { print pid, $0 }'
  fi
}

remove() {
  began=$(date +%s)
  while those=$(running); [ -n "$those" ]; do
    works=$(printf '%s\n' "$those" | sed -n 's|.* keep .*/sessions/\([^/]*\)/.*|\1|p' | sort -u) open=$(printf '%s\n' "$those" | grep -v -e ' serve ' -e ' keep ' || :)
    if [ -z "$works$open" ]; then
      [ $(($(date +%s) - began)) -lt 20 ] || fail "a session of furb does not end, and nothing was taken away: $those"
      kill $(printf '%s\n' "$those" | cut -d ' ' -f 1) 2>/dev/null || :
    elif [ $(($(date +%s) - began)) -ge 6 ]; then  # what he closed or stopped a moment ago needs some time to end
      [ -z "$open" ] || fail "a window of furb is still open, and nothing was taken away. Close each one, and run the same line again"
      fail "a session still works, and nothing was taken away. This ends its work, then run the same line again:$(for one in $works; do printf '\n  %s --in %s stop' "$(near "$LINK")" "$one"; done)"
    fi
    sleep 0.5
  done
  [ -n "$(stand)" ] || [ -L "$LINK" ] || { echo "no furb stands here that this script brought"; exit; }
  case "$(readlink "$LINK" 2>/dev/null || :)" in "$DATA"/*) rm -f "$LINK" ;; esac
  stand | while read -r one; do rm -rf "$one"; done
  rm -rf "$DATA"/.new.* "$DATA"/python-* "$DATA/.bin"; rmdir "$DATA" 2>/dev/null || :
  rm -rf "$HOME/.cache/furb-v2/compiled" "$HOME/.cache/furb-v2/imports"; rmdir "$HOME/.cache/furb-v2" 2>/dev/null || :
  case "$(readlink "$KEPT/furb" 2>/dev/null || :)" in "$DATA"/*) rm -f "$KEPT/furb" ;; esac
  for file in "${ZDOTDIR:-$HOME}/.zshrc" "$HOME/.bash_profile" "$HOME/.bash_login" "$HOME/.profile" "$HOME/.bashrc" "${XDG_CONFIG_HOME:-$HOME/.config}/fish/conf.d/furb.fish"; do
    grep -qsF "$MARK" "$file" || continue
    rest=$(grep -vF "$MARK" "$file" || :; echo x); rest=${rest%x}
    if [ -n "$rest" ]; then printf %s "$rest" > "$file"; else rm -f "$file"; fi  # into the file that stands, which can be a link
  done
  echo "furb is gone from this machine. Your sessions stay in $(near "$KEPT"), and your settings in ~/.config/furb"
}

main() {
  [ -n "${HOME:-}" ] || fail "HOME names no folder"
  [ "$(id -u)" != 0 ] || [ -z "${SUDO_USER:-}" ] || fail "run it without sudo: it goes into your own folders and needs no right of root"
  DATA=${XDG_DATA_HOME:-$HOME/.local/share}/furb BIN=$HOME/.local/bin KEPT=${FURB_HOME:-$HOME/.furb}; LINK=$BIN/furb
  PATH=$(printf %s "$PATH" | tr : '\n' | grep -v "^$DATA/.*/python/" | paste -sd : -)  # an agent can run this too, and finds the Python of furb there
  case "$*" in "") install ;; --remove) remove ;; --package) BIN=$DATA/.bin LINK=$DATA/.bin/furb; install ;; *) fail "it takes no word but --remove" ;; esac
}

main "$@"  # last, so half a script that came does nothing

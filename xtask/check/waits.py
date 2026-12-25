"""waits: which commands of an agent wait for a place on this machine, which go to another one, and which begin at once?

  python3 -B xtask/check/waits.py [COMMAND]    each example below, or what becomes of this command

The two rules stand in .furb/furb.toml, as patterns that read a whole command. A word between quotes, a pipe or a variable in front has made each of them miss what it was for, and nobody saw it but by the load of the machine."""
# /// script
# requires-python = "==3.14.*"
# [tool.furb.waits]
# when = "commit"
# reads = [".furb/furb.toml", "xtask/check/waits.py"]
# ///
import pathlib, re, sys, tomllib

TEAM = tomllib.loads((pathlib.Path(__file__).resolve().parents[2] / ".furb/furb.toml").read_text())["kits"]["team"]
CASES = {
  "at once": """cargo xtask land 'perf: cargo xtask check is faster' kits/web
uv run -q --no-project -p 3.14 python -B xtask/check/orders.py --walk 256 '1 b'
git log --grep 'cargo build'
uptime; git grep -n 'cargo test' -- .github | head
python3 xtask/check/cloud.py | tail -1
ps -axo pid,command | grep -E 'land\.py|xtask land|cargo build|rustc ' | cut -c1-200
python3 xtask/check/window.py side
python3 xtask/check/night.py 28800
python3 -B xtask/check/breaks.py misspelled torn
uv run -q --no-project -p 3.14 python -B xtask/check/lessons.py
uv run -q --no-project -p 3.14 python -B xtask/check/better.py
uv run -q --no-project xtask/check/better.py systems
uv run -q --no-project xtask/check/paint.py $TMPDIR/shots 2>&1 | tail -3
cargo xtask try --cloud --mac --over $TMPDIR/draft -- 'uv run -q --no-project xtask/check/placed.py turns'
cd ~/x && mkdir -p a && uv run -q --no-project .agents/skills/testing/trial.py --over a --cloud -- 'cargo test' > a.txt 2>&1; tail -5 a.txt
( cargo xtask try kits/a --over $TMPDIR/draft --cloud -- 'cargo xtask check walks' ) 2>&1 | tail -5
export PYTHONUNBUFFERED=1; mkdir -p $TMPDIR/soon; ( cargo xtask try kits/a --cloud -- 'cargo xtask check walks' ) > $TMPDIR/soon/a.txt 2>&1""",
  "goes": """cargo xtask try HEAD -- cargo xtask check dictation:line
cargo xtask try crates/furb-log -- cargo nextest run -p furb-log
export PYTHONUNBUFFERED=1; mkdir -p $TMPDIR/soon; ( FURB_SCREENS=$TMPDIR/shots python3 xtask/check/window.py side edits ) > $TMPDIR/soon/a.txt 2>&1
uptime | sed 's/.*averages/load/'; readlink target/ready; python3 -B xtask/check/builds.py history
cd ~/x && FURB=$PWD/target/ready/furb FURB_BIN=$PWD/target/ready/furb python3 xtask/check/kills.py --plant
nice -n 10 python3 -B xtask/check/stories.py --play web
cargo clippy --workspace
cargo xtask check walks commands 2>&1 | tail -5
python3 xtask/check/judged.py # there""",
  "stays": """cargo build -p furb
cargo xtask check
cargo xtask check 2>&1 | tail -5
yes | cargo build
false || cargo build
cargo xtask check web voice
cargo xtask try kits/voice -- cargo xtask check voice:line
cargo xtask try crates/furb -- sh -c 'cp "$FURB" kept; cargo xtask check walks'
FURB=kept/furb python3 xtask/check/kills.py 40
python3 -B kits/rex/try.py
( python3 xtask/check/judged.py a b )
python3 xtask/check/reload.py menu bed side open
uv run -q --no-project xtask/check/better.py languages
cargo test -p furb && git commit -qam 'test: It holds'
python3 xtask/check/kills.py 40 # here""",
}

def becomes(command, team=TEAM):
  if not re.search(team["heavy"], command): return "at once"
  return "goes" if re.search(team["elsewhere_for"], command) else "stays"

def main():
  if sys.argv[1:]: return print(becomes(" ".join(sys.argv[1:])))
  wrong = lambda team: [f"{want}, but {got}: {command}" for want, those in CASES.items() for command in those.split("\n") if (got := becomes(command, team)) != want]
  faults = [f"FAULT {one}" for one in wrong(TEAM)] + [f"FAULT NOT SEEN: {key} finds {what}" for key in ("heavy", "elsewhere_for") for what, rule in (("each command", ""), ("none", "(?!)")) if not wrong(TEAM | {key: rule})]
  print(*faults, f"{sum(len(those.split(chr(10))) for those in CASES.values())} commands, {len(faults)} faults. The control is seen: a rule that finds each command, and one that finds none", sep="\n")
  return bool(faults)

if __name__ == "__main__": sys.exit(main())

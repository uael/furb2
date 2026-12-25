"""The list of projects has his repositories on GitHub, and fetches one."""
import os, pathlib, re, subprocess

GH = '''#!/bin/sh
echo "$@" >> "$0.said"
[ -e "$0.out" ] && { echo "To get started with GitHub CLI, please run:  gh auth login" >&2; exit 4; }
case "$1 $2" in
  "api "*) echo '[["ada/shop", "Sells cats"], ["ada/red-door", "A door that opens by itself"], ["ada/hall", null]]' ;;
  "repo clone") while [ ! -e "$0.go" ]; do sleep 0.1; done
    [ "$3" = ada/hall ] && { echo "fatal: the hall is locked" >&2; exit 1; }
    mkdir "$4" && cd "$4" && git init -q && git remote add origin "https://github.com/$3.git" ;;
esac
'''

def fetches(w):
  """A press on the project shows his repositories on GitHub below his projects, without the one that stands here, each with the folder in which it goes. One that fails says why. One that he picks says that it comes, and once it stands a press begins a session there with what he wrote. With no sign-in one row says what is missing."""
  furb = lambda *words: subprocess.run([w.furb, *words], env={**os.environ, "FURB_HOME": str(w.base / "home"), "FURB_AGENT": ""}, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout.strip()
  code = w.base / "code/github.com/ada"; shop = code / "shop"; shop.mkdir(parents=True)
  subprocess.run("git init -q && git remote add origin git@github.com:ada/shop.git", shell=True, cwd=shop, check=True)
  other = furb("sessions", "new", str(shop)); furb("--in", other, "say", "Feed the cat"); furb("sessions", "rename", other, "Feed the cat")
  bin_ = w.base / "bin"; bin_.mkdir(exist_ok=True); gh = bin_ / "gh"; gh.write_text(GH); gh.chmod(0o755); out = pathlib.Path(f"{gh}.out"); out.touch()
  gone = lambda words: w.until(rf"(?s)\A(?!.*{words})")
  w.kill(); w.size = 150, 40; w.env["PATH"] = f"{bin_}:{os.environ['PATH']}"; w.open(); w.until(r"to main +script.*▪ ", 60); w.until("Or go on with"); w.type("Paint it"); w.until("┃ Paint it")
  lists = lambda: (w.press(*w.find(r"(?<=▪ )" + w.room.name + r"(?=\b.*\d+ ki)")), w.until("Search your projects"))
  lists(); w.until("Your repositories on GitHub +.*not here", 30); w.type("your rep"); w.until("Run gh auth login"); w.shown("fetches_signed_out"); w.type("\x1b"); gone("Search your projects"); out.unlink()
  w.kill(); w.open(); w.until(r"to main +script.*▪ ", 60); w.rest(1); lists(); w.until("ada/red-door.*on GitHub", 90); assert not re.search("(?m)^ +ada/shop", w.text()), f"one that stands here is offered again:\n{w.text()}"
  w.shown("fetches"); w.type("red"); w.until(f"goes into .*code/github.com/ada/red-door"); w.shown("fetches_where"); w.press(*w.find("ada/red-door")); w.until("Fetching ada/red-door into"); w.shown("fetches_comes")
  assert not (code / "red-door").exists(), "half of it stands in its place"
  pathlib.Path(f"{gh}.go").touch(); w.until("ada/red-door is in .*begin there", 30); assert "Fetching" not in w.text(), w.text(); w.shown("fetches_there")
  lists(); w.type("hall"); w.until("ada/hall"); w.press(*w.find("ada/hall")); w.until("ada/hall was not fetched: fatal: the hall is locked", 30); assert not (code / "hall").exists()
  w.press(*w.find("begin there")); w.until("What shall we do in red-door", 60); w.until("┃ Paint it"); w.shown("fetches_begun")

WINDOWS = {"fetches": ('say("Begun.")', fetches)}
WINDOW_PLANTS = {"fetches": ("if name.lower() in stand: continue", "if False: continue", "hub.py")}

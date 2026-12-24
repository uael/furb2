"""What strain shows, in the real window, with a `ps` of our own that calls one command of the agent as large as the machine, and all others idle."""
import os

def full(w):
  """The side names the agent and the command that fills the machine, and in a window with no side the foot says that it is full."""
  bin_ = w.base / "bin"
  bin_.mkdir(exist_ok=True)
  (bin_ / "ps").write_text(f"""#!/bin/sh
/bin/ps "$@" | sed -E -e 's/^( *[0-9]+ +[0-9]+ +)[0-9.,]+/\\10.0/' -e 's/^( *[0-9]+ +[0-9]+ +)0.0( +sleep 41)$/\\1{100 * os.cpu_count()}.0\\2/'
"""); (bin_ / "ps").chmod(0o755)
  w.until("to main +script"); w.kill()
  w.size, w.env = (170, 45), {"PATH": f"{bin_}:{os.environ['PATH']}"}; w.daemon(); w.open()
  w.until("to main +script"); w.type("go\r"); w.until("CPU full +main, sleep 41 +\\d+ of \\d+", 25)
  w.kill(); w.size = (70, 40); w.open(); w.until("CPU full", 25)
WINDOWS = {"full": ('await bash("sleep 41")', full)}
WINDOW_PLANTS = {"full": ("me.now - a.at >= 10", "me.now - a.at >= 9999")}

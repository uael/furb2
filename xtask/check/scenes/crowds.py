import re, subprocess, sys
NEEDS = ["invite"]
WORDS = """await config("kits.agents.most", "0", place="session")
for n in range(12): await start_agent(f"hand{n}")
say("It is done")"""
PLANT = '@on("line")\ndef _(said): me.quiet = 0\n'
COUNTS = '''import types
n = types.SimpleNamespace(lines=0, drew=0)
@on("line")
def _(said): n.lines += "commands" in said or "agents" in said
@wrap("top")
def _(below):
  n.drew += 1
  return column(below, text(f"heard {n.lines} lines, drew {n.drew} frames"))
'''
SLOW = '''#!/usr/bin/env python3
import os, subprocess, sys, time
door = subprocess.Popen([os.path.dirname(os.path.abspath(__file__)) + "/door", *sys.argv[1:]], stdout=subprocess.PIPE)
for line in door.stdout: sys.stdout.buffer.write(line); sys.stdout.flush(); time.sleep(0.05)
'''

def crowds(w):
  """A window opens through a slow link on a session with many agents: what the session says of those that he does not look at draws no frame for each line."""
  main = sys.modules["__main__"]
  w.until("Describe a task, or ask anything"); w.type("go\r"); w.until("(?m)^ +It is done"); w.rest(1)
  key, his = main.Link(w.base).person("bob")
  tools, kits = w.base / "ssh/bob-bin", w.base / "bob/kits"
  (tools / "ssh").rename(tools / "door"); (tools / "ssh").write_text(SLOW); (tools / "ssh").chmod(0o755)
  (kits / "counts").mkdir(parents=True); (kits / "counts/window.py").write_text(COUNTS); (kits / "counts/kit.toml").write_text('about = "counts"\ndefault = true\n')
  if (w.base / "home/kits/zz").exists(): (kits / "zz").symlink_to(w.base / "home/kits/zz")
  subprocess.run([main.FURB, "say", f"/invite bob {key}"], cwd=w.room, env=main.around(w.base), check=True, capture_output=True, timeout=60)
  other = type(w)(w.base, env=his, place=f"far:{w.room}"); other.until("(?m)^ +It is done"); other.rest(3)
  lines, drew = map(int, re.search(r"heard (\d+) lines, drew (\d+) frames", other.text()).groups())
  print(f"    {lines} lines, {drew} frames")
  assert lines >= 12 and drew < lines * 1.5, f"{drew} frames for {lines} lines\n{other.text()}"

"""after.py: when a check was stopped or killed, what it started goes too.

`place` and `goes` of xtask/check/kills.py start it once for each process that opens a session, and tell it each folder by a line. The pipe between the two ends with that process, however it ended, also by a SIGKILL. Then each
daemon and each command that still runs on such a folder is ended. The folder goes too, but for a check that ended by itself, which says so in its last line: one with a fault leaves its folder on purpose, to be read.
What a killed check leaves can still write there for a moment, such as a clone of git that works from another folder, so the folder is taken away again until it is gone. One that stays has a line in `after.log` beside all folders of checks.
No name is searched for but those of these folders, so nothing of a person and of another check is met. xtask/check/gone.py proves it."""
# /// script
# [tool.furb]  # no check: xtask/check/kills.py starts it
# ///
import re, os, shutil, signal, subprocess, sys, time

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.tmp/after.log")

def said(*command): return subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout.splitlines()

def lives(folder):
  """The daemons and the supervisors of a folder, with all that they started, and what works in it with no terminal: a command can outlive both, and names neither."""
  names = "|".join(re.escape(name) for name in {folder, os.path.realpath(folder)})
  rows = [row for line in said("ps", "-axo", "pid=,ppid=,tty=,command=") if len(row := line.split(None, 3)) == 4]
  those = {int(row[0]) for row in rows if re.search(f" (serve|keep) (\\S+ )?({names})(/|$)", row[3]) or row[1] == "1" and re.search(f" ({names})(/|\\s|$)", row[3])}  # one that lost its parent and names the folder is of the check too
  bare, at = {int(row[0]) for row in rows if row[2] in ("??", "?")}, 0
  for line in said("lsof", "-w", "-a", "-d", "cwd", "-u", str(os.getuid()), "-Fpn"):
    if line[0] == "p": at = int(line[1:])
    elif line[0] == "n" and at in bare and re.match(f"({names})(/|$)", line[1:]): those.add(at)
  found = set()
  while those:
    found |= those
    those = {int(row[0]) for row in rows if int(row[1]) in found} - found
  return found

def over(folder, whole):
  for _ in range(200):  # a daemon that ends can start one more command
    if not (those := lives(folder)):
      if whole: shutil.rmtree(folder, ignore_errors=True)
      if not whole or not os.path.exists(folder): break
    for pid in those:
      try: os.kill(pid, signal.SIGKILL)
      except OSError: pass
    time.sleep(0.05)
  if whole and os.path.exists(folder):
    with open(LOG, "a") as log: log.write(f"{time.strftime('%d %H:%M')} {folder} stays with {len(os.listdir(folder))} entries, after 200 tries\n")
  if whole: return
  if os.path.exists(f"{folder}/.of"): os.utime(f"{folder}/.of")  # aired() of xtask/check/kills.py takes it away an hour from now

if __name__ == "__main__":
  *folders, last = [*sys.stdin.read().splitlines()] or [""]
  if last != "well": folders.append(last)
  for folder in folders:
    if folder: over(folder, last != "well")

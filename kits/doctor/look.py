#!/usr/bin/env python3
"""What /doctor asks of the machine of the session. It only reads.

stdin {}                  {"free": bytes, "all": bytes, "git": "" or why it does not run, "gets": the command that brings git here, "writes": whether furb can keep something}
      {"files": [path]}   {"files": {path: when it last changed}}, without those that are gone
It runs on the python3 of the machine, 3.9 on macOS."""
import json, os, pathlib, shutil, subprocess, sys

BRINGS = ("apt-get", "sudo apt-get install -y git"), ("dnf", "sudo dnf install -y git"), ("pacman", "sudo pacman -S --noconfirm git"), ("zypper", "sudo zypper install -y git"), ("apk", "sudo apk add git"), ("brew", "brew install git")


def runs(*words):
  return subprocess.run(words, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8).returncode == 0


def git():
  """Why git does not run here, and what brings it. On macOS its name stands there before it does, and to call it then opens a window of Apple, so its folder is asked for first."""
  at = shutil.which("git")
  if at == "/usr/bin/git" and sys.platform == "darwin" and not runs("xcode-select", "-p"): return "macOS has it once its command line tools are there", "xcode-select --install"
  if not at: return "it is not on this machine", next((line for name, line in BRINGS if shutil.which(name)), "")
  return ("" if runs(at, "--version") else "%s does not run" % at), ""


def main(asks):
  if "files" in asks: return {"files": {path: os.stat(path).st_mtime for path in asks["files"] if os.path.exists(path)}}
  home = pathlib.Path(os.environ["FURB_SESSION"]).parents[1]
  disk = shutil.disk_usage(str(home))
  why, gets = git()
  return {"free": disk.free, "all": disk.total, "git": why, "gets": gets, "writes": os.access(str(home), os.W_OK), "home": str(home)}


if __name__ == "__main__":
  try: got = main(json.load(sys.stdin))
  except (OSError, subprocess.SubprocessError) as no: got = {"why": str(no)}
  print(json.dumps(got))

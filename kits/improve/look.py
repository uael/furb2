#!/usr/bin/env python3
"""look: the steps of the loop that repairs furb in this session, and whether it runs, as JSON for the window. xtask/check/repair.py writes them and holds the file while it runs."""
import fcntl, json, os

MOST = 300000  # bytes of the newest steps

def main():
  try: file = open(os.path.join(os.environ.get("FURB_SESSION", "."), ".repair/steps"), "rb")
  except FileNotFoundError: return {"runs": False, "steps": []}
  with file:
    size = file.seek(0, 2)
    file.seek(max(0, size - MOST))
    rows = file.read().decode(errors="replace").split("\n")[size > MOST:-1]
    try: fcntl.flock(file, fcntl.LOCK_SH | fcntl.LOCK_NB); runs = False
    except BlockingIOError: runs = True
  return {"runs": runs, "steps": [json.loads(row) for row in rows]}

print(json.dumps(main()))

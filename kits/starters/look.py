#!/usr/bin/env python3
"""look: what the window and the verbs ask of the machine of the session, as JSON. "part" names the file beside this one that answers: offers, machine, project or session. The imports name them, for xtask/check/eye.py. It only reads, on the python3 of the machine, 3.9 on macOS."""
import json, subprocess, sys
sys.dont_write_bytecode = True  # a kit stands in a folder that nobody writes to

def main(part, asks):
  if part == "offers": import offers; return offers.main(asks)
  if part == "machine": import machine; return machine.main(asks)
  if part == "project": import project; return project.main(asks)
  if part == "sessions": import session; return session.main({"most": asks["sessions"]})
  raise KeyError(part)

try: asks = json.load(sys.stdin); got = main(asks.pop("part"), asks)
except (OSError, ValueError, KeyError, subprocess.SubprocessError) as no: got = {"why": "%s: %s" % (type(no).__name__, no)}
print(json.dumps(got))

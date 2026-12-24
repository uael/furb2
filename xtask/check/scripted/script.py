#!/usr/bin/env python3
"""A provider for checks: the reply after n replies is part n of the file `words` beside it, and the last part comes again. n counts those that the
history still holds, so after a forget() or a way back the parts begin again. It writes each
piece after a form feed only once the file go<n>.<piece> stands in the folder of the session, so a check holds a reply where it wants."""
import json, pathlib, sys, time

ask, here = json.loads(pathlib.Path("ask.json").read_text()), pathlib.Path(sys.argv[0]).resolve()
words = here.with_name("words").read_text().split("\n---\n")
n = sum(name.startswith("reply") for name, _ in ask["history"])
print(json.dumps({"spent": {"read": 900, "written": 90, "new": 4, "out": 0}}), flush=True)  # what it says at the end does not name these, so only a reply that is stopped has them
for i, piece in enumerate(words[min(n, len(words) - 1)].split("\f")):
  while i and not (here.parents[3] / f"go{n}.{i}").exists(): time.sleep(0.01)
  print(json.dumps({"text": piece}), flush=True)
print(json.dumps({"done": {"used": 1000 + n, "usd": 0.5, "plan": True}}), flush=True)

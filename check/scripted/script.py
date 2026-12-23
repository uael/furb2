#!/usr/bin/env python3
"""A provider for checks: the reply after n replies is part n of the file `words` beside it, and the last part comes again."""
import json, pathlib, sys

ask = json.loads(pathlib.Path("ask.json").read_text())
words = pathlib.Path(sys.argv[0]).resolve().with_name("words").read_text().split("\n---\n")
n = sum(name.startswith("reply") for name, _ in ask["history"])
print(json.dumps({"text": words[min(n, len(words) - 1)]}), flush=True)
print(json.dumps({"done": {"used": 1000 + n, "usd": 0.5, "plan": True}}), flush=True)

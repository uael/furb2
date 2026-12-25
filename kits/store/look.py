#!/usr/bin/env python3
"""The kits that agents made for this session, with what each one changes, for the list of them in the window. It only reads.

It prints {"made": [{"name", "about", "does": [words], "drawn", "at"}, ..]}, the newest first. It runs on the python3 of the machine, 3.9 on macOS."""
import ast, json, os, pathlib, re, sys

PARTS = {"top": "the head", "room": "the page", "screen": "the page", "list": "the page", "input": "the input", "steers": "the row of the model", "foot": "the foot", "counts": "the foot", "offers": "the foot", "side": "the side", "near": "the sessions", "work": "the wishes", "changed": "the changed files",
  "context": "the context", "accounts": "the accounts", "talk": "each message", "program": "each program", "ask": "each question", "card": "the row of an agent", "call": "each act", "inks": "the colors", "theme": "the colors", "deeds": "the list of ctrl+p", "says": "what you send", "welcome": "the first page"}


def does(agent, window):
  """What a kit changes, in the order in which a person meets it: commands, keys, then the parts of the page."""
  try: verbs = [one.name for one in ast.parse(agent).body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef)) and one.name[0] != "_" and not one.decorator_list]
  except SyntaxError: verbs = []
  verbs += [name.rstrip("_") for name in re.findall(r"(?m)^@command.*\n(?:@.*\n)*(?:async )?def (\w+)", window)]
  keys = [key for row in re.findall(r"(?m)^@key\((.*)\)", window) for key in re.findall(r"[\"']([^\"']+)[\"']", row)]
  parts = [PARTS.get(name.split()[0], name) for _, name in re.findall(r"(?m)^@(wrap|widget)\([\"']([^\"']+)", window) if _ == "wrap"]
  return [*dict.fromkeys([*(f"/{name}" for name in verbs), *keys, *parts])]


def made(folder):
  for kit in folder.glob("[!.]*") if folder.is_dir() else ():
    texts = {name: (kit / name).read_text(errors="replace") if (kit / name).is_file() else "" for name in ("kit.toml", "agent.py", "window.py")}
    if not texts["kit.toml"]: continue
    about = re.search(r"(?m)^about = (\".*\")$", texts["kit.toml"])
    about = json.loads(about[1]) if about else ""
    yield {"name": kit.name, "about": "" if about.endswith("made for this session") else about, "does": does(texts["agent.py"], texts["window.py"]), "drawn": bool(texts["window.py"]), "at": max(one.stat().st_mtime for one in kit.iterdir())}


if __name__ == "__main__":
  json.load(sys.stdin)
  print(json.dumps({"made": sorted(made(pathlib.Path(os.environ["FURB_SESSION"]) / ".furb/kits"), key=lambda one: -one["at"])}))

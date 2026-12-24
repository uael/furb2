#!/usr/bin/env python3
"""try.py: does the server of Chrome DevTools take each word that the kit gives it? It is asked for its tools at the version and with the options of the kit, for a browser of an agent and for that of the person. No browser begins and nobody is asked. It needs Node, and the network once.
Its first way into the browser of a person was refused for one word, which the option beside it had taken away, after he had said yes."""
# /// script
# [tool.furb.browser]
# when = "change"
# reads = ["kits/browser"]
# ///
import asyncio, json, os, pathlib, re, shlex, subprocess, sys, threading, types

HERE = pathlib.Path(__file__).resolve().parent

def spoken(text, mine):
  """What each verb of the kit gives to which tool, and the command of the server."""
  said = []
  def call(mine, tool, words, show=None):
    got = asyncio.get_running_loop().create_future(); got.set_result("1: a (http://a) [selected]\n[image/png: /tmp/a.png]"); said.append((tool, {*words})); return got
  async def seen(path): pass
  names: dict = {"re": re, "span": lambda *_: None, "say": print, "shorten": lambda text, most: text, "Refused": RuntimeError, "asyncio": asyncio, "settings": {"folder": ""}, "me": types.SimpleNamespace(name="a"),
           "kits": {"sight": types.SimpleNamespace(view_image=seen)}, "on": lambda *_: lambda f: f, "random": __import__("random")}
  exec(compile("from __future__ import annotations\n" + text, "agent.py", "exec"), names)
  names["_call"], names["_who"] = call, lambda: "a"
  async def all_():
    p = await names["browser"]("a.b", mine); await names["browser"](mine=mine)
    for one in p.read(), p.click("1"), p.fill("1", "a"), p.press("Enter"), p.wait("a"), p.go(), p.go("a.b"), p.run("() => 1", "1"), p.look(), p.look("1"), p.look(full=True), p.console(), p.close(): await one
  asyncio.run(all_())
  return names["_HOW"][mine], said

def taken(command):
  """The words that each tool of that server takes."""
  run = subprocess.Popen(shlex.split(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, cwd=os.path.expanduser("~"))
  bound = threading.Timer(60, run.kill); bound.start()
  try:
    def put(**what): run.stdin.write(json.dumps({"jsonrpc": "2.0", **what}) + "\n"); run.stdin.flush()
    put(id=1, method="initialize", params={"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "furb", "version": "1"}}); run.stdout.readline()
    put(method="notifications/initialized"); put(id=2, method="tools/list")
    for line in run.stdout:
      if (got := json.loads(line)).get("id") == 2: return {tool["name"]: {*tool["inputSchema"].get("properties", {})} for tool in got["result"]["tools"]}
    sys.exit(f"FAULT the server ended or said nothing in 60 s, as with no network at its first start: {command}")
  finally: bound.cancel(); run.stdin.close(); run.kill(); run.wait()

def wrong(text, mine, tools={}):
  command, said = spoken(text, mine)
  if command not in tools: tools[command] = taken(command)
  if len(said) < 14: return [f"only {len(said)} calls were made"]
  return [f"{tool} knows no {', '.join(sorted(words - tools[command].get(tool, set())))}" for tool, words in said if words - tools[command].get(tool, set()) or tool not in tools[command]]

def main():
  text = (HERE / "agent.py").read_text(); bad = 0
  for mine in False, True:
    if found := wrong(text, mine): bad += 1; print(f"FAULT {'his browser' if mine else 'a browser of an agent'}: {'; '.join(found)}")
  plant = text.replace("**({} if mine else", '**({"background": True} if mine else')
  if plant == text or wrong(plant, True) != ["new_page knows no background"]: bad += 1; print("NOT SEEN: a word that the server does not know")
  print(f"browser: 2 ways, 1 planted fault, {bad} faults"); sys.exit(bool(bad))

if __name__ == "__main__":
  try: main()
  except FileNotFoundError as x: sys.exit(f"FAULT this needs Node, whose npx is not here: {x}")

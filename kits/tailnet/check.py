"""A person turns the way of his phone on and off by one command, and names a device as he reads it, also one of several words."""
LINES = {"/tailnet end Red phone": {"act": "end", "device": "Red phone"}, "/tailnet on": {"act": "on"}}

def named(texts, Walk):
  """What he types reaches the program as he wrote it, and with no word it says how things stand."""
  for line, words in ("/tailnet", "''"), ("/tailnet on", "on"), ("/tailnet end Red phone; rm x", "end 'Red phone; rm x'"):
    w = Walk(texts, ["tailnet"]); w.step("kit", "tailnet", texts["tailnet"], {"folder": "/kits/tailnet"}); w.command(line)
    ran = [a[2][0] for a in w.open.values() if a[0] == "bash"]
    if ran != [f"python3 /kits/tailnet/tailnet.py {words}"]: return f"{line} runs {ran}"

SCENES = {"a device is named": named}
PLANTS = [("a name of several words falls apart", "return bash(shlex.join([", "return bash(' '.join(["), ("the name of the device is lost", "act, *[device] * bool(device)", "act")]

def signs_anew(w):
  """In the last week of the sign-in of this machine a row above the input says so, and a press gives the page for a new one. With months left it says nothing."""
  import importlib.util, json, pathlib, time
  at = w.base / "home/tailnet"; at.mkdir(); (at / "socket").touch(); node = at / "node"
  node.write_text(f"""#!/bin/sh
case "$3" in *login*) mv '{at}/next' '{at}/now';; esac
cat '{at}/now'
"""); node.chmod(0o755)
  spec = importlib.util.spec_from_file_location("build_of_tailnet", pathlib.Path(signs_anew.__code__.co_filename).with_name("build.py")); build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
  (at / "node.of").write_text(build.digest())  # so that nothing is built
  def says(file, days, state="Running", url=""): (at / file).write_text(json.dumps({"state": state, "url": url, "ends": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + days * 86400)), "name": "furb-mini.tail.net", "login": "ada", "code": "THE CODE", "devices": {}, "windows": {}, "machines": []}))
  def anew(): w.kill(); w.open(); w.until("to main +script", 60)
  w.until("to main +script"); says("now", 100); anew(); w.rest(3); assert "Your phone" not in w.text(), w.text()
  says("now", -1, "NeedsLogin"); anew(); w.until("Your phone no longer reaches furb-mini.*sign in anew", 30)
  says("now", 5.5); says("next", 5.5, url="https://login.test/a1"); anew(); w.until("Your phone reaches furb-mini for 5 more days.*sign in anew", 30); w.shown("signs_anew")
  w.press(*w.find("sign in anew")); w.until("https://login.test/a1", 40); assert "for 5 more days" not in w.text(), w.text()

WINDOWS = {"signs_anew": ('say("heard")', signs_anew, {".keep": ""})}
WINDOW_PLANTS = {"signs_anew": ("  if days is None or", "  if True or days is None or")}

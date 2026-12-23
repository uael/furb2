LINES = {"/pane npm run dev": {"command": "npm run dev"}, "/pane side=tab git diff": {"command": "git diff", "side": "tab"}, "/reveal a shot.png": {"what": "a shot.png"}}
PROGRAMS = ["p = Pane('block:1'); await p.type('x'); await p.press('ctrl+c'); await p.screen(grep('x'))", "print(await Pane('block:1').ended())", "await reveal('a.png')"]

def in_a_pane(w):
  """ctrl+o, the menu of an agent and /beside open it in a pane of Rex as one more window of the session, where a typed word reaches that agent. It gets one
  pane, the setting opens another below it with no focus, and a Rex that does not answer is told."""
  import json, os, pathlib, runpy, sys, time
  tried = runpy.run_path(str(pathlib.Path(in_a_pane.__code__.co_filename).with_name("try.py")))  # its stand-in for the command rex
  bin_, settings = w.base / "bin", w.base / "home/furb.toml"
  bin_.mkdir(); (bin_ / "rex").write_text(tried["WORLD"]); (bin_ / "rex").chmod(0o755)
  desk = tried["Desk"](str(w.base), "", str(bin_))
  w.until("to main +script"); w.type("/start_agent writer\r"); w.until("2 agents"); w.kill()
  settings.write_text(settings.read_text() + "kits.rex.on = true\n")
  w.size, w.env = (170, 45), {**desk.env, "REX_BLOCK": "block:me"}; w.open(); w.until("writer +(now|\\d+[ms])")
  def comes(holds, what):
    end = time.monotonic() + 20
    while not holds(desk.now):
      assert time.monotonic() < end, f"{what}: {desk.now}\n{w.text()}"
      w.read(0.05)
  w.until("⌃O in a pane"); w.type("\x0f"); w.until("Which agent opens in a pane"); w.type("\r")
  comes(lambda now: now["made"], "the key opened no pane")
  (block, how, words), = desk.now["made"]
  assert how == "right" and words[-2:] == ["--agent", "writer"] and desk.now["focus"] == block, desk.now
  pane = type(w)(w.base, run=["/usr/bin/env", *(f"{key}={value}" for key, value in desk.env.items()), f"REX_BLOCK={block}", *words])
  pane.until("Say something to writer"); pane.type("hello\r"); pane.until("heard")
  assert [json.loads(line)[4] for line in w.rows("select said from entry where kind = 'message'", "writer")] == ["hello"], "what he typed in the pane did not reach the agent once"
  pane.type("\x0f"); pane.until("this is the pane of writer")
  def again(act, what):
    desk.put({**desk.now, "focus": "block:me"}); act()
    comes(lambda now: now["focus"] == block or len(now["made"]) > 1, f"{what} did not go to the pane that stands")
    assert len(desk.now["made"]) == 1, f"{what} opened a second pane: {desk.now}"
  again(lambda: w.type("/beside writer\r"), "the command")
  def menu(): w.press(*w.find("writer +(now|\\d+[ms])"), 2); w.until("open it in a pane"); w.press(*w.find("open it in a pane"))
  again(menu, "the menu")
  desk.put({**desk.now, "focus": "block:me"})
  settings.write_text(settings.read_text() + 'kits.rex.agents = ["writer", "helper"]\n')
  w.type("/start_agent helper\r"); comes(lambda now: len(now["made"]) > 1, "the setting opened no pane")
  for one in w, pane: one.rest(1)
  _, (_, how, words) = desk.now["made"]
  assert (how, words[-1], desk.now["focus"]) == ("below", "helper", "block:me"), desk.now
  (w.base / "down").touch(); w.type("/beside helper\r"); w.until("No pane of Rex opens: .*cannot connect")

WINDOWS = {"in_a_pane": ('say("heard")', in_a_pane)}
WINDOW_PLANTS = {"in_a_pane": ("  tell([agent], open=agent)", "  pass")}

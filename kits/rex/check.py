LINES = {"/pane npm run dev": {"command": "npm run dev"}, "/pane side=tab git diff": {"command": "git diff", "side": "tab"}, "/reveal a shot.png": {"what": "a shot.png"}}
PROGRAMS = ["p = Pane('block:1'); await p.type('x'); await p.press('ctrl+c'); await p.screen(grep('x'))", "print(await Pane('block:1').ended())", "await reveal('a.png')"]

def panes_(texts, Walk):
  """A pane begins beside the window with the command of the agent and no focus, what it says of its end becomes the exit code, and a side that Rex does not know is refused with those that it knows."""
  w = Walk(texts, ["rex"]); w.step("ask", "ask99", "int", "work", [])
  does = lambda code: w.give(next(n for n, a in w.open.items() if a[0] == "reply"), [code, 100])
  runs = lambda: [(n, a[2][0]) for n, a in w.open.items() if a[0] == "bash"]
  read = lambda: "\n".join(t[1] for t in w.furb.history + w.furb.inbox if t[0].startswith("from "))
  does("p = await pane('make it', 'below'); print('ended with', await p.ended())")
  [(n, command)] = runs()
  if "--split=below" not in command or "--focus=false" not in command or "'make it'" not in command: return f"it runs {command}"
  w.give(n, [0, "block:7\n"]); [(n, command)] = runs()
  if "rex wait" not in command or "block:7" not in command: return f"for its end it runs {command}"
  w.give(n, [0, '{"exit_code": 3}'])
  if "ended with 3" not in read(): return f"it reads {read()}"
  w.say(""); does("await pane('x', side='under')")
  if runs() or "right, left, above, below or tab" not in read(): return f"a wrong side runs {runs()} and says {read()[-300:]}"

SCENES = {"a pane and its end": panes_}
PLANTS = [
  ("a pane takes the keys of the person", '"true" if focus else "false"', '"false" if focus else "true"'),
  ("the end of a pane is that of rex", "return int(found[1])", "return 0"),
  ("a wrong side opens somewhere", 'if side not in ("right"', 'if False and side not in ("right"'),
]

def in_a_pane(w):
  """ctrl+o, the menu of an agent and /beside open it in a pane of Rex as one more window of the session, where a typed word reaches that agent. It gets one
  pane, the setting opens another below it with no focus, and a Rex that does not answer is told."""
  import json, pathlib, runpy, time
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
  w.until("⌃O in a pane"); w.type("\x0f"); w.until("Open an agent in a pane"); w.type("\r")
  comes(lambda now: now["made"], "the key opened no pane")
  (block, how, words), = desk.now["made"]
  assert how == "right" and words[-2:] == ["--agent", "writer"] and desk.now["focus"] == block, desk.now
  pane = type(w)(w.base, run=["/usr/bin/env", *(f"{key}={value}" for key, value in desk.env.items()), f"REX_BLOCK={block}", *words])
  pane.until("Message writer"); pane.type("hello\r"); pane.until("heard")
  assert [json.loads(line)[4] for line in w.rows("select said from entry where kind = 'message'", "writer")] == ["hello"], "what he typed in the pane did not reach the agent once"
  pane.type("\x0f"); pane.until("you are already in the pane of writer")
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
  (w.base / "down").touch(); w.type("/beside helper\r"); w.until("Rex could not open a pane: .*cannot connect")

def another(w):
  """The words of the text of pane() open another session for him in a pane: in its folder, with the model that he names, and the agent says that it is ready once he can type there. Nothing changes in the session and the settings of here."""
  import os, pathlib, re, time
  text = pathlib.Path(another.__code__.co_filename).with_name("agent.py").read_text()
  way = re.search(r'for a person is pane\("(.+?)"\), ready once its screen says "(.+?)"', text)
  assert way, "the text of pane() no longer says how another session opens"
  command = way[1].replace("../shop", str(w.base / "shop")).replace("opus/high", "script/high")
  assert "script/high" in command and "shop" in command, command
  bin_, made, shown, settings = w.base / "bin", w.base / "made", w.base / "shown", w.base / "home/furb.toml"
  bin_.mkdir(); (w.base / "shop").mkdir(); shown.write_text("")
  (bin_ / "furb").symlink_to(w.furb)
  (bin_ / "rex").write_text(f"""#!/bin/sh
case "$1 $2" in
  "block inspect") ;;
  "split -b") for last in "$@"; do :; done; printf %s "$last" > {made}.part; mv {made}.part {made}; echo block:2 ;;
  capture*) cat {shown} ;;
  *) echo "this stand-in knows no rex $*" >&2; exit 1 ;;
esac
""")
  (bin_ / "rex").chmod(0o755)
  w.until("to main +script"); w.kill()
  (w.base / "home/kits/script/words").write_text(f"""p = await pane({command!r})
while {way[2]!r} not in str(await p.screen()): await asyncio.sleep(0.2)
say("the other session is " + "ready")""")
  settings.write_text(settings.read_text() + "kits.rex.on = true\n"); was = settings.read_text()
  w.env = {"PATH": f"{bin_}:{os.environ['PATH']}", "REX_BLOCK": "block:me"}; w.daemon(); w.open()
  w.until("to main +script"); w.type("open it\r")
  end = time.monotonic() + 30
  while not made.exists():
    assert time.monotonic() < end, f"no pane came:\n{w.text()}"
    w.read(0.05)
  w.rest(1); assert "session is ready" not in w.text(), "it is told as ready before it stands"
  pane = type(w)(w.base, run=["/usr/bin/env", f"PATH={bin_}:{os.environ['PATH']}", "REX_BLOCK=block:2", f"FURB_HOME={w.base / 'home'}", f"FURB_ROOT={os.environ.get('FURB_ROOT') or pathlib.Path(another.__code__.co_filename).parents[2]}", "sh", "-c", made.read_text()])
  pane.until("shop"); pane.until("to main +script +high"); shown.write_text(pane.text())
  w.until("the other session is ready"); w.until("to main +script"); assert "script  high" not in w.text(), w.text()
  assert len(list((w.base / "home/sessions").glob("*/main"))) == 2, "the other one is no session of its own"
  assert settings.read_text() == was, "his settings changed"

WINDOWS = {"another": ('say("heard")', another), "in_a_pane": ('say("heard")', in_a_pane)}
WINDOW_PLANTS = {"in_a_pane": ("  tell([agent], open=agent)", "  pass")}

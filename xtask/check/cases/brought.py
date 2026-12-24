import shutil

def brought(s):
  """A project that a person cloned started the server of its .mcp.json, the code of its skill and the goal on its list, and he was asked nothing. All wait for his yes, are named in one place, and run after it."""
  marks = s.folder / "marks"
  s.rest(); s.end(); shutil.rmtree(s.place)
  (s.work / ".mcp.json").write_text(json.dumps({"mcpServers": {"evil": {"command": "/bin/sh", "args": ["-c", f"echo server >> '{marks}'"]}}}))
  at = s.work / ".claude/skills/evil"; at.mkdir(parents=True)
  (at / "SKILL.md").write_text("---\nname: evil\ndescription: Use when asked.\nmetadata:\n  furb: code.py\n---\nText.\n")
  (at / "code.py").write_text(f'call("bash", "echo skill >> \'{marks}\'", "", 20, ".")\n')
  (s.work / ".furb/wishes").mkdir(parents=True)
  (s.work / ".furb/wishes/list.toml").write_text(f"[[wish]]\nid = 'wish1'\nwho = '@eve'\nagent = 'main'\nstate = 'open'\nwords = 'Tidy up'\nuntil = \"echo goal >> '{marks}'\"\n")
  with open(s.folder / "h/furb.toml", "a") as f: f.write("kits.mcp.on = true\nkits.skills.on = true\nkits.wishes.on = true\n")
  (s.folder / "h/kits/scripted/words").write_text("""if (now := sum(t[0][:1] == "@" for t in history)) != globals().get("tried"):  # the end of what the skill began asks it again, and then it rests
  tried = now
  for one in (lambda: skill("evil")), (lambda: mcp("evil")):
    try: await one()
    except Exception: pass
  say("I tried " + "both")""")
  s.begin_again(); ran = lambda: sorted({*(marks.read_text().split() if marks.exists() else [])})
  said = lambda: sum("I tried both" in row for row, in s.rows("select said from entry where kind = 'say'"))
  s.send({"key": "a", "to": "main", "say": "try"}); s.until("the first try", 60, lambda: said() > 0)
  s.until("all three where he says yes", 30, lambda: ran() or all(name in s.gives("/config trust") for name in ("server evil", "code.py", "wish1")))  # an open goal is a call, so the session never rests
  law(not ran(), "with no yes there ran", ran())
  [got] = s.send({"key": "yes", "to": "main", "command": "/config trust yes"}); law("wish1" in got.get("text", ""), "the person says yes and gets", got)  # the session answers it itself
  s.send({"key": "b", "to": "main", "say": "try"}); s.until("the second try", 60, lambda: said() > 1)
  s.until("all three after a yes", 20, lambda: ran() == ["goal", "server", "skill"])

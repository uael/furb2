def justmade(s):
  """A person who turned a kit on right after it was made was told that no kit has that name, for half a second."""
  s.rest()
  names = [f"zork{n}" for n in range(8)]
  def on(name):
    at = s.folder / "h/kits" / name; at.mkdir(parents=True)
    (at / "agent.py").write_text(f"def {name}():\n  return 7\n"); (at / "kit.toml").write_text('about = "A kit."\ndefault = false\n')
    return s.send({"key": name, "to": "main", "command": f"/config kits.{name}.on yes"})[0]
  # Eight in a row take less than the time between two looks at the files, so no look can come before each.
  for name in names: law("row" in (got := on(name)), "a kit that was made just now is refused", got)
  s.until("each of them", 60, lambda: all(s.gives(f"/config kits.{name}.on").startswith(f"kits.{name}.on = true") for name in names))
  [got] = s.send({"key": "none", "to": "main", "command": "/config kits.zorn.on yes"})
  law("no kit has the name zorn" in got.get("why", ""), "a kit that nobody made gives", got)
